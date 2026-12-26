# Figma page inventory

The PNG exports in [`pages_png/`](pages_png/) are the current visual references for the frontend. This inventory maps them to the SRS screen list and notes design states that still need a clear reference. These states can be dialogs, sheets, or variants of an existing page; they do not all need separate routes.

## Existing designs

| Figma export | Screen or flow | SRS coverage |
| --- | --- | --- |
| `1 Home.png` | Home and browse listings | FR-MP-01, 02, 04 |
| `2 Listing detail.png` | Listing details and listing actions | FR-MP-03, 07; FR-SI-05 |
| `3 Post an item.png` | Create listing form | FR-LM-01 to 05; reuse the form for editing |
| `4 Chat.png` | Conversation view | FR-SI-01 to 04 |
| `5 Propose exchange.png` | Choose offered listings and send a proposal | FR-EX-01, 02 |
| `6 Register.png` | Registration and sign-in tabs | FR-UM-01 to 04 |
| `7 My listings.png` | Owner listing management | FR-LM-05 to 08 |
| `8 Interested people.png` | Giveaway interest list and recipient choice | FR-GA-01 to 03, 07 |
| `9 Exchanges.png` | Sent and received proposals and exchange actions | FR-EX-03 to 07 |
| `10 Messages.png` | Conversation list and unread indicators | FR-SI-01, 02, 04 |
| `11 Profile.png` | Profile and activity | FR-UM-05, 06, 08 |
| `12 Community.png` | Community feed and post comments entry | FR-SI-06 to 08 |
| `13 Filters.png` | Marketplace filters | FR-MP-05 |
| `14 Admin reports.png` | Admin report queue and status filters | FR-AD-03, 08 |
| `15 Admin review.png` | Report review, removal, suspension, dismissal | FR-AD-04 to 06 |
| `16 Admin categories and log.png` | Category management and admin action log | FR-AD-07, 08 |

## Design states to add or confirm

- **Notifications:** list, unread count or badge, mark one read, and mark all read (FR-SI-09). The message screen's alert indicator does not show the notification list or read actions.
- **Reporting content:** report form with reason and optional details, plus confirmation after submission (FR-AD-01, 02). The listing and community designs show report entry points, but not the form.
- **Giveaway reservation lifecycle:** selected recipient, reserved listing, handover, and cancel-selection states (FR-GA-03 to 05). The interested-people design shows choosing a recipient, but not what the owner and recipient see afterward.
- **Profile editing:** edit form or dialog for display name, photo, bio, area, and password change (FR-UM-05, 07). The profile screen has an Edit entry point, but the edit state is not shown.
- **Community post creation:** composer with optional image selection and preview, plus a post's comment thread (FR-SI-06, 08). The feed shows an inline text entry and comment counts; the image and thread states are not clear.
- **Admin dashboard/history:** report history filtered by status and reason, if implementing optional FR-AD-08. The existing queue and action log cover some of this, but the reason filter and dashboard summary are not visible.

The create-listing design can also serve listing edits, and the sign-in tab can serve login. Confirm those reuse choices with the responsible owners before drawing duplicate screens.
