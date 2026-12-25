import { Badge, Button, Card, EmptyState } from "../../ui";
import "./GiveawayInterestList.css";

export default function GiveawayInterestList({
  interests = [],
  selectedRecipientId,
  onSelectRecipient,
  onHandover,
  onCancelSelection,
  busyAction,
}) {
  if (interests.length === 0) {
    return (
      <EmptyState
        title="No interested people"
        description="Share the listing to find another student."
      />
    );
  }

  return (
    <div className="giveaway-interest-list">
      {interests.map((interest) => (
        <Card variant="person" key={interest.id}>
          <div className="giveaway-interest-list__row">
            <div>
              <strong>{interest.display_name || `User ${interest.user_id}`}</strong>
              {interest.note ? <p>{interest.note}</p> : null}
            </div>
            {interest.selected ? (
              <Badge variant="accepted">Selected</Badge>
            ) : (
              <Button
                size="small"
                onClick={() => onSelectRecipient?.(interest.user_id)}
                loading={busyAction === `select:${interest.user_id}`}
              >
                Choose
              </Button>
            )}
          </div>
        </Card>
      ))}

      {selectedRecipientId ? (
        <div className="giveaway-interest-list__actions">
          <Button onClick={onHandover} loading={busyAction === "handover"}>
            Mark as given
          </Button>
          <Button
            variant="outline"
            onClick={onCancelSelection}
            loading={busyAction === "cancel"}
          >
            Cancel selection
          </Button>
        </div>
      ) : null}
    </div>
  );
}
