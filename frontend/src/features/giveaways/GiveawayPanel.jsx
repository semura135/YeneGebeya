import { useEffect, useState } from "react";
import { Badge, Button, Card, FormField } from "../../ui";
import { giveawayApi } from "./api";
import GiveawayInterestList from "./GiveawayInterestList";
import "./GiveawayPanel.css";

export default function GiveawayPanel({
  listing,
  api = giveawayApi,
  viewerActions,
  accessToken,
  authenticated = false,
  onLogin,
  isOwner = Boolean(viewerActions?.isOwner),
  isSelectedRecipient = Boolean(viewerActions?.isSelectedRecipient),
}) {
  const [interests, setInterests] = useState([]);
  const [note, setNote] = useState("");
  const [loading, setLoading] = useState(Boolean(isOwner));
  const [error, setError] = useState("");
  const [busyAction, setBusyAction] = useState("");
  const [handoverCompleted, setHandoverCompleted] = useState(false);
  const [interestRecorded, setInterestRecorded] = useState(
    Boolean(viewerActions?.interest),
  );

  const selectedInterest = interests.find((interest) => interest.selected);
  const selectedRecipientId =
    selectedInterest?.user_id ?? listing?.selected_recipient_id ?? null;

  useEffect(() => {
    if (!isOwner || !listing?.id) return undefined;

    let active = true;

    api
      .listInterests(listing.id, accessToken)
      .then((items) => {
        if (active) setInterests(items);
      })
      .catch((requestError) => {
        if (active) setError(requestError.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [api, isOwner, listing?.id, accessToken]);

  async function runAction(action, operation) {
    setBusyAction(action);
    setError("");

    try {
      await operation();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setBusyAction("");
    }
  }

  async function expressInterest() {
    await runAction("interest", async () => {
      await api.expressInterest(listing.id, note, accessToken);
      setInterestRecorded(true);
    });
  }

  async function withdrawInterest() {
    await runAction("withdraw", async () => {
      await api.withdrawInterest(listing.id, accessToken);
      setInterestRecorded(false);
    });
  }

  async function selectRecipient(userId) {
    await runAction(`select:${userId}`, async () => {
      const selected = await api.selectRecipient(listing.id, userId, accessToken);

      setInterests((current) =>
        current.map((interest) =>
          interest.user_id === selected.user_id
            ? { ...interest, selected: true }
            : { ...interest, selected: false },
        ),
      );
    });
  }

  async function handover() {
    await runAction("handover", async () => {
      await api.handover(listing.id, accessToken);
      setHandoverCompleted(true);
      setInterests([]);
    });
  }

  async function cancelSelection() {
    await runAction("cancel", async () => {
      await api.cancelSelection(listing.id, accessToken);

      setInterests((current) =>
        current.map((interest) => ({ ...interest, selected: false })),
      );
    });
  }

  if (!listing || listing.type !== "giveaway") return null;

  if (listing.removed) {
    return (
      <Card variant="exchange">
        <strong>Giveaway unavailable</strong>
        <p>This giveaway is no longer available.</p>
      </Card>
    );
  }

  if (isOwner) {
    if (loading) {
      return <p role="status">Loading interested people...</p>;
    }

    if (handoverCompleted || listing.status === "unavailable") {
      return (
        <Card variant="exchange">
          <strong>Giveaway completed</strong>
          <p>This giveaway has been marked as given away.</p>
        </Card>
      );
    }

    return (
      <section className="giveaway-panel" aria-labelledby="giveaway-interests-heading">
        <h2 id="giveaway-interests-heading">Interested people</h2>
        <Badge variant="giveaway">Give away</Badge>

        <GiveawayInterestList
          interests={interests}
          selectedRecipientId={selectedRecipientId}
          onSelectRecipient={selectRecipient}
          onHandover={handover}
          onCancelSelection={cancelSelection}
          busyAction={busyAction}
          error={error}
        />
      </section>
    );
  }

  if (isSelectedRecipient) {
    if (listing.status === "unavailable") {
      return (
        <Card variant="exchange">
          <strong>Giveaway handover completed</strong>
        </Card>
      );
    }
    return (
      <Card variant="exchange">
        <strong>You were selected</strong>
        <p>Meet in a public place and check the item before handover.</p>
      </Card>
    );
  }

  if (listing.status !== "available") return null;

  if (!authenticated) {
    return (
      <Card>
        <strong>Interested in this giveaway?</strong>
        <p>Sign in to express interest.</p>
        <Button type="button" onClick={onLogin} disabled={!onLogin}>
          I'm interested
        </Button>
      </Card>
    );
  }

  return (
    <Card variant="exchange">
      {interestRecorded ? (
        <>
          <strong>Interest recorded</strong>

          <Button
            variant="outline"
            onClick={withdrawInterest}
            loading={busyAction === "withdraw"}
            disabled={Boolean(busyAction)}
          >
            Withdraw interest
          </Button>
        </>
      ) : (
        <>
          <FormField
            label="Note (optional)"
            name={`giveaway-note-${listing.id}`}
            type="textarea"
            value={note}
            onChange={(event) => setNote(event.target.value)}
            helperText="Maximum 300 characters"
            error={
              note.length > 300 ? "Note must be 300 characters or fewer" : undefined
            }
          />

          {error ? (
            <p role="alert" className="giveaway-panel__error">
              {error}
            </p>
          ) : null}

          <Button
            onClick={expressInterest}
            loading={busyAction === "interest"}
            disabled={note.length > 300 || Boolean(busyAction)}
          >
            I'm interested
          </Button>
        </>
      )}
    </Card>
  );
}
