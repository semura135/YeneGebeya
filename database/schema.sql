-- =====================================================================
-- YeneGebeya: PostgreSQL 15+ schema
-- Source of truth for the initial Alembic migration (owner: Solomon).
-- Conventions
--   * Text + CHECK constraints instead of PG enums (easier Alembic changes).
--   * Timestamps are timestamptz (UTC). Money is numeric(12,2) in ETB.
--   * Soft delete = removed flag (BR-07). Hard deletes only on child rows.
--   * The database guards what it cheaply can (shape, uniqueness, simple
--     cross-table rules). Workflow rules (state transitions, notifications)
--     live in the service layer, with row locks (see NOTES at the bottom).
-- =====================================================================

CREATE EXTENSION IF NOT EXISTS citext;   -- case-insensitive email and names
CREATE EXTENSION IF NOT EXISTS pg_trgm;  -- fast ILIKE search (FR-MP-02)

-- ---------------------------------------------------------------------
-- Reference data
-- ---------------------------------------------------------------------
CREATE TABLE areas (
    id         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name       citext  NOT NULL UNIQUE,
    is_active  boolean NOT NULL DEFAULT true
);

CREATE TABLE categories (
    id         integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name       citext  NOT NULL UNIQUE,
    is_active  boolean NOT NULL DEFAULT true
);

-- ---------------------------------------------------------------------
-- Users (owner: Natnael)
-- ---------------------------------------------------------------------
CREATE TABLE users (
    id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name          varchar(100) NOT NULL CHECK (char_length(trim(full_name)) >= 2),
    display_name       varchar(50)  NOT NULL CHECK (char_length(trim(display_name)) >= 2),
    email              citext       NOT NULL UNIQUE CHECK (char_length(email) <= 254),
    password_hash      text         NOT NULL,
    photo_path         text,
    bio                varchar(300),
    area_id            integer REFERENCES areas(id),
    role               text    NOT NULL DEFAULT 'user'   CHECK (role IN ('user', 'admin')),
    status             text    NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'suspended')),
    suspension_reason  text,
    failed_login_count integer NOT NULL DEFAULT 0 CHECK (failed_login_count >= 0),  -- NFR-SE-07
    locked_until       timestamptz,
    created_at         timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT suspended_needs_reason
        CHECK (status <> 'suspended' OR suspension_reason IS NOT NULL)
);
CREATE INDEX users_area_idx ON users (area_id);

-- ---------------------------------------------------------------------
-- Listings (owner: Simretemedhn)
-- ---------------------------------------------------------------------
CREATE TABLE listings (
    id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    owner_id           bigint  NOT NULL REFERENCES users(id),
    title              varchar(100)  NOT NULL CHECK (char_length(trim(title)) >= 3),
    description        varchar(2000) NOT NULL CHECK (char_length(trim(description)) >= 10),
    category_id        integer NOT NULL REFERENCES categories(id),
    condition          text    NOT NULL CHECK (condition IN ('new', 'like_new', 'good', 'fair')),
    type               text    NOT NULL CHECK (type IN ('sale', 'giveaway', 'exchange')),
    price              numeric(12,2) CHECK (price > 0 AND price <= 1000000),
    wanted_description varchar(500),
    area_id            integer NOT NULL REFERENCES areas(id),
    status             text    NOT NULL DEFAULT 'available'
                               CHECK (status IN ('available', 'reserved', 'unavailable')),
    closed_reason      text    CHECK (closed_reason IN ('sold', 'given_away', 'exchanged', 'withdrawn')),
    removed            boolean NOT NULL DEFAULT false,
    created_at         timestamptz NOT NULL DEFAULT now(),
    updated_at         timestamptz NOT NULL DEFAULT now(),

    -- FR-LM-02 / FR-LM-03: price only on sales, wanted text only on exchanges
    CONSTRAINT price_matches_type
        CHECK ((type = 'sale' AND price IS NOT NULL) OR (type <> 'sale' AND price IS NULL)),
    CONSTRAINT wanted_matches_type
        CHECK ((type = 'exchange' AND wanted_description IS NOT NULL
                AND char_length(trim(wanted_description)) > 0)
               OR (type <> 'exchange' AND wanted_description IS NULL)),
    -- closed_reason is set exactly when the listing is Unavailable, and fits the type
    CONSTRAINT closed_reason_matches_status
        CHECK ((status = 'unavailable') = (closed_reason IS NOT NULL)),
    CONSTRAINT closed_reason_matches_type
        CHECK (closed_reason IS NULL OR closed_reason = 'withdrawn'
               OR (type = 'sale'     AND closed_reason = 'sold')
               OR (type = 'giveaway' AND closed_reason = 'given_away')
               OR (type = 'exchange' AND closed_reason = 'exchanged'))
);
-- Browse: newest Available first, 20 per page (FR-MP-01), with optional filters (FR-MP-05)
CREATE INDEX listings_browse_idx   ON listings (created_at DESC, id DESC)
    WHERE status = 'available' AND NOT removed;
CREATE INDEX listings_category_idx ON listings (category_id, created_at DESC)
    WHERE status = 'available' AND NOT removed;
CREATE INDEX listings_type_idx     ON listings (type, created_at DESC)
    WHERE status = 'available' AND NOT removed;
CREATE INDEX listings_area_idx     ON listings (area_id, created_at DESC)
    WHERE status = 'available' AND NOT removed;
CREATE INDEX listings_owner_idx    ON listings (owner_id, status);
-- Keyword search (FR-MP-02): query with title ILIKE '%q%' OR description ILIKE '%q%'
CREATE INDEX listings_title_trgm   ON listings USING gin (title gin_trgm_ops);
CREATE INDEX listings_desc_trgm    ON listings USING gin (description gin_trgm_ops);

CREATE TABLE listing_images (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    listing_id bigint   NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    file_path  text     NOT NULL,
    thumb_path text     NOT NULL,
    position   smallint NOT NULL CHECK (position BETWEEN 1 AND 5),  -- caps images at 5 (FR-LM-04)
    UNIQUE (listing_id, position)
);

-- ---------------------------------------------------------------------
-- Giveaways (owner: Semira)
-- ---------------------------------------------------------------------
CREATE TABLE giveaway_interests (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    listing_id bigint  NOT NULL REFERENCES listings(id) ON DELETE CASCADE,
    user_id    bigint  NOT NULL REFERENCES users(id),
    note       varchar(300),
    selected   boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (listing_id, user_id)                                   -- FR-GA-01
);
-- BR-03: at most one selected recipient per giveaway
CREATE UNIQUE INDEX giveaway_one_selected_idx ON giveaway_interests (listing_id) WHERE selected;
CREATE INDEX giveaway_user_idx ON giveaway_interests (user_id);

-- ---------------------------------------------------------------------
-- Exchanges (owner: Zufan)
-- ---------------------------------------------------------------------
CREATE TABLE exchange_proposals (
    id                 bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    target_listing_id  bigint NOT NULL REFERENCES listings(id),
    proposer_id        bigint NOT NULL REFERENCES users(id),
    message            varchar(500),
    status             text   NOT NULL DEFAULT 'pending'
                       CHECK (status IN ('pending', 'accepted', 'rejected', 'withdrawn',
                                         'closed', 'completed', 'cancelled')),
    proposer_confirmed boolean NOT NULL DEFAULT false,   -- both must confirm (decision 3)
    owner_confirmed    boolean NOT NULL DEFAULT false,
    created_at         timestamptz NOT NULL DEFAULT now(),
    updated_at         timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT completed_needs_both
        CHECK (status <> 'completed' OR (proposer_confirmed AND owner_confirmed))
);
-- One pending proposal per proposer per target; one accepted proposal per target (BR-03)
CREATE UNIQUE INDEX exchange_one_pending_idx  ON exchange_proposals (target_listing_id, proposer_id)
    WHERE status = 'pending';
CREATE UNIQUE INDEX exchange_one_accepted_idx ON exchange_proposals (target_listing_id)
    WHERE status = 'accepted';
CREATE INDEX exchange_proposer_idx ON exchange_proposals (proposer_id, created_at DESC);
CREATE INDEX exchange_target_idx   ON exchange_proposals (target_listing_id, status);

CREATE TABLE exchange_offer_items (
    proposal_id bigint NOT NULL REFERENCES exchange_proposals(id) ON DELETE CASCADE,
    listing_id  bigint NOT NULL REFERENCES listings(id),
    PRIMARY KEY (proposal_id, listing_id)
);
CREATE INDEX exchange_offer_listing_idx ON exchange_offer_items (listing_id);

-- ---------------------------------------------------------------------
-- Messaging and notifications (owner: Yostina)
-- ---------------------------------------------------------------------
CREATE TABLE conversations (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_a_id       bigint NOT NULL REFERENCES users(id),
    user_b_id       bigint NOT NULL REFERENCES users(id),
    listing_id      bigint REFERENCES listings(id) ON DELETE SET NULL,
    created_at      timestamptz NOT NULL DEFAULT now(),
    last_message_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT ordered_participants CHECK (user_a_id < user_b_id),  -- BR-06: always (low, high)
    -- one conversation per pair per listing; NULL listing counts as one value (PG 15+)
    CONSTRAINT one_conversation_per_pair UNIQUE NULLS NOT DISTINCT (user_a_id, user_b_id, listing_id)
);
CREATE INDEX conversations_a_idx ON conversations (user_a_id, last_message_at DESC);
CREATE INDEX conversations_b_idx ON conversations (user_b_id, last_message_at DESC);

CREATE TABLE messages (
    id              bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,   -- polling uses ?after_id=
    conversation_id bigint NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    sender_id       bigint NOT NULL REFERENCES users(id),
    body            varchar(2000) NOT NULL CHECK (char_length(trim(body)) >= 1),
    sent_at         timestamptz NOT NULL DEFAULT now(),
    read_at         timestamptz
);
CREATE INDEX messages_conv_idx   ON messages (conversation_id, id);
CREATE INDEX messages_unread_idx ON messages (conversation_id, sender_id) WHERE read_at IS NULL;

CREATE TABLE notifications (
    id           bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    recipient_id bigint NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    type         text   NOT NULL CHECK (type IN (
                   'message', 'giveaway_interest', 'giveaway_selected', 'giveaway_handed_over',
                   'exchange_proposed', 'exchange_accepted', 'exchange_rejected',
                   'exchange_withdrawn', 'exchange_closed', 'exchange_completed',
                   'exchange_cancelled', 'comment', 'content_removed',
                   'account_suspended', 'account_reinstated')),
    link         text   NOT NULL,
    is_read      boolean NOT NULL DEFAULT false,
    created_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX notifications_recipient_idx ON notifications (recipient_id, created_at DESC);
CREATE INDEX notifications_unread_idx    ON notifications (recipient_id) WHERE NOT is_read;

-- ---------------------------------------------------------------------
-- Community (owner: Kedist)
-- ---------------------------------------------------------------------
CREATE TABLE posts (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    author_id  bigint NOT NULL REFERENCES users(id),
    body       varchar(2000) NOT NULL CHECK (char_length(trim(body)) >= 1),
    image_path text,
    removed    boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX posts_feed_idx ON posts (created_at DESC, id DESC) WHERE NOT removed;

CREATE TABLE comments (
    id         bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    author_id  bigint NOT NULL REFERENCES users(id),
    listing_id bigint REFERENCES listings(id) ON DELETE CASCADE,
    post_id    bigint REFERENCES posts(id)    ON DELETE CASCADE,
    body       varchar(500) NOT NULL CHECK (char_length(trim(body)) >= 1),
    removed    boolean NOT NULL DEFAULT false,
    created_at timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT comment_has_one_target CHECK (num_nonnulls(listing_id, post_id) = 1)
);
CREATE INDEX comments_listing_idx ON comments (listing_id, created_at) WHERE listing_id IS NOT NULL;
CREATE INDEX comments_post_idx    ON comments (post_id, created_at)    WHERE post_id IS NOT NULL;

-- ---------------------------------------------------------------------
-- Moderation (owner: Natnael)
-- ---------------------------------------------------------------------
CREATE TABLE reports (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reporter_id bigint NOT NULL REFERENCES users(id),
    target_type text   NOT NULL CHECK (target_type IN ('listing', 'user', 'post', 'comment')),
    target_id   bigint NOT NULL,                       -- polymorphic: validated in the service
    reason      text   NOT NULL CHECK (reason IN
                  ('spam', 'prohibited_item', 'scam_fraud', 'offensive', 'other')),
    details     varchar(500),
    status      text   NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'resolved', 'dismissed')),
    handled_by  bigint REFERENCES users(id),
    action_taken text,
    handled_at  timestamptz,
    created_at  timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT handled_fields_match_status
        CHECK ((status = 'open' AND handled_by IS NULL AND handled_at IS NULL)
            OR (status <> 'open' AND handled_by IS NOT NULL AND handled_at IS NOT NULL))
);
-- "You have already reported this" (3.2.7.5)
CREATE UNIQUE INDEX reports_one_open_per_reporter_idx
    ON reports (reporter_id, target_type, target_id) WHERE status = 'open';
CREATE INDEX reports_queue_idx  ON reports (status, created_at);          -- oldest-first queue
CREATE INDEX reports_target_idx ON reports (target_type, target_id);      -- "2 earlier reports"

-- Append-only audit log of admin actions (FR-AD-08, audit constraint 2.4)
CREATE TABLE admin_actions (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    admin_id    bigint NOT NULL REFERENCES users(id),
    action      text   NOT NULL CHECK (action IN
                  ('remove_content', 'dismiss_report', 'suspend_user', 'reinstate_user',
                   'category_added', 'category_renamed', 'category_deactivated')),
    target_type text,
    target_id   bigint,
    report_id   bigint REFERENCES reports(id),
    reason      text,
    created_at  timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX admin_actions_created_idx ON admin_actions (created_at DESC);

-- =====================================================================
-- Triggers: small integrity rules that are cheap to guard in the database
-- =====================================================================

-- updated_at maintenance
CREATE FUNCTION set_updated_at() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN NEW.updated_at := now(); RETURN NEW; END $$;
CREATE TRIGGER listings_updated_at  BEFORE UPDATE ON listings
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
CREATE TRIGGER proposals_updated_at BEFORE UPDATE ON exchange_proposals
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- BR-01: listing type and owner never change after creation
CREATE FUNCTION listings_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.type <> OLD.type THEN
        RAISE EXCEPTION 'listing type is fixed at creation (BR-01)';
    END IF;
    IF NEW.owner_id <> OLD.owner_id THEN
        RAISE EXCEPTION 'listing owner cannot change';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER listings_immutable_trg BEFORE UPDATE ON listings
    FOR EACH ROW EXECUTE FUNCTION listings_immutable();

-- BR-05 + FR-GA-07: interest only on someone else's giveaway
CREATE FUNCTION interest_valid() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE l listings%ROWTYPE;
BEGIN
    SELECT * INTO l FROM listings WHERE id = NEW.listing_id;
    IF l.type <> 'giveaway' THEN RAISE EXCEPTION 'interest is only allowed on giveaway listings'; END IF;
    IF l.owner_id = NEW.user_id THEN RAISE EXCEPTION 'owners cannot express interest in their own giveaway (BR-05)'; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER interest_valid_trg BEFORE INSERT ON giveaway_interests
    FOR EACH ROW EXECUTE FUNCTION interest_valid();

-- FR-EX-02: proposals go to someone else's exchange listing
CREATE FUNCTION proposal_valid() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE l listings%ROWTYPE;
BEGIN
    SELECT * INTO l FROM listings WHERE id = NEW.target_listing_id;
    IF l.type <> 'exchange' THEN RAISE EXCEPTION 'target must be an exchange listing'; END IF;
    IF l.owner_id = NEW.proposer_id THEN RAISE EXCEPTION 'cannot propose on your own listing (BR-05)'; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER proposal_valid_trg BEFORE INSERT ON exchange_proposals
    FOR EACH ROW EXECUTE FUNCTION proposal_valid();

-- FR-EX-01/02: 1 to 5 offered items, owned by the proposer, never the target itself
CREATE FUNCTION offer_item_valid() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE p exchange_proposals%ROWTYPE; l listings%ROWTYPE;
BEGIN
    SELECT * INTO p FROM exchange_proposals WHERE id = NEW.proposal_id;
    SELECT * INTO l FROM listings WHERE id = NEW.listing_id;
    IF l.owner_id <> p.proposer_id THEN RAISE EXCEPTION 'offered items must belong to the proposer'; END IF;
    IF NEW.listing_id = p.target_listing_id THEN RAISE EXCEPTION 'cannot offer the target listing'; END IF;
    IF (SELECT count(*) FROM exchange_offer_items WHERE proposal_id = NEW.proposal_id) >= 5 THEN
        RAISE EXCEPTION 'at most 5 offered items per proposal';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER offer_item_valid_trg BEFORE INSERT ON exchange_offer_items
    FOR EACH ROW EXECUTE FUNCTION offer_item_valid();

-- FR-SI-01: only the two participants can send messages; keep last_message_at current
CREATE FUNCTION message_valid() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE c conversations%ROWTYPE;
BEGIN
    SELECT * INTO c FROM conversations WHERE id = NEW.conversation_id;
    IF NEW.sender_id NOT IN (c.user_a_id, c.user_b_id) THEN
        RAISE EXCEPTION 'sender is not a participant of this conversation';
    END IF;
    UPDATE conversations SET last_message_at = NEW.sent_at WHERE id = NEW.conversation_id;
    RETURN NEW;
END $$;
CREATE TRIGGER message_valid_trg BEFORE INSERT ON messages
    FOR EACH ROW EXECUTE FUNCTION message_valid();

-- =====================================================================
-- Views
-- =====================================================================

-- FR-UM-08: profile activity counts, derived from closed listings
CREATE VIEW user_activity AS
SELECT u.id AS user_id,
       count(*) FILTER (WHERE l.closed_reason = 'sold')       AS sold,
       count(*) FILTER (WHERE l.closed_reason = 'given_away') AS given_away,
       count(*) FILTER (WHERE l.closed_reason = 'exchanged')  AS exchanged
FROM users u
LEFT JOIN listings l ON l.owner_id = u.id AND NOT l.removed
GROUP BY u.id;

-- =====================================================================
-- NOTES for module owners
-- 1. Status changes go through set_listing_status() (Simretemedhn). It locks the
--    listing row (SELECT ... FOR UPDATE) and checks available -> reserved, so two
--    simultaneous accepts or selections cannot both succeed (BR-03/04).
--    When locking several listings, lock them in ascending id order.
-- 2. Services never commit; the endpoint commits once (NFR-RE-03).
-- 3. Public API responses must never include users.email or password_hash (NFR-PR-01).
-- 4. reports.target_id and admin_actions.target_id are polymorphic: the service
--    validates that the target exists.
-- 5. Content shown to the public must filter on NOT removed (BR-07). Suspended
--    owners' listings are hidden at query time (BR-08) by joining users.status.
-- 6. Ratings (survey request, "4.9 rating" in the designs) are NOT in this schema yet;
--    add a `ratings` table when the team decides to include them.
-- =====================================================================
