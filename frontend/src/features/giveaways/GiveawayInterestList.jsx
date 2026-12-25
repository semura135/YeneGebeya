import { Badge, Button, Card, EmptyState } from "../../ui";
import "./GiveawayInterestList.css";

export default function GiveawayInterestList({
  interests = [],
  selectedRecipientId,
  onSelectRecipient,
  onHandover,
  onCancelSelection,
  busyAction,
  error,
}) {
  const hasSelection = selectedRecipientId != null;
  const isBusy = Boolean(busyAction);

  if (interests.length === 0) {
    return (
      <>
        {error ? (
          <p role="alert" className="giveaway-interest-list__error">
            {error}
          </p>
        ) : null}

        <EmptyState
          title="No interested people"
          description="Share the listing to find another student."
        />
      </>
    );
  }

  return (
    <div className="giveaway-interest-list">
      {error ? (
        <p role="alert" className="giveaway-interest-list__error">
          {error}
        </p>
      ) : null}

      <div className="giveaway-interest-list__items">
        {interests.map((interest) => {
          const isSelected =
            interest.selected ||
            (selectedRecipientId != null &&
              String(interest.user_id) === String(selectedRecipientId));

          return (
            <Card
              variant="exchange"
              padding="medium"
              selected={isSelected}
              key={interest.id ?? interest.user_id}
            >
              <div className="giveaway-interest-list__row">
                <div className="giveaway-interest-list__person">
                  <strong>{interest.display_name || `User ${interest.user_id}`}</strong>

                  {interest.note ? <p>{interest.note}</p> : null}
                </div>

                {isSelected ? (
                  <Badge variant="accepted">Selected</Badge>
                ) : (
                  <Button
                    size="small"
                    onClick={() => onSelectRecipient?.(interest.user_id)}
                    loading={busyAction === `select:${interest.user_id}`}
                    disabled={isBusy || hasSelection}
                  >
                    Choose
                  </Button>
                )}
              </div>
            </Card>
          );
        })}
      </div>

      {hasSelection ? (
        <div className="giveaway-interest-list__actions">
          <Button
            onClick={onHandover}
            loading={busyAction === "handover"}
            disabled={isBusy}
          >
            Mark as given
          </Button>

          <Button
            variant="outline"
            onClick={onCancelSelection}
            loading={busyAction === "cancel"}
            disabled={isBusy}
          >
            Cancel selection
          </Button>
        </div>
      ) : null}
    </div>
  );
}
