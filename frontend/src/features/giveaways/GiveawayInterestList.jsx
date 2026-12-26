import { Badge, Button, Card } from "../../ui";
import "./GiveawayInterestList.css";

export default function GiveawayInterestList({
  interests = [],
  selectedRecipientId = null,
  onSelectRecipient,
  onHandover,
  onCancelSelection,
  busyAction = "",
  error = "",
}) {
  if (interests.length === 0) {
    return (
      <div className="giveaway-interest-list">
        {error && (
          <p className="giveaway-interest-list__error" role="alert">
            {error}
          </p>
        )}
        <h3>No interested people</h3>
        <p>When someone expresses interest, they will appear here.</p>
      </div>
    );
  }

  return (
    <div className="giveaway-interest-list">
      {error && (
        <p className="giveaway-interest-list__error" role="alert">
          {error}
        </p>
      )}

      <div className="giveaway-interest-list__items">
        {interests.map((interest) => {
          const user = interest.user ?? {};
          const userId = interest.user_id ?? user.id;
          const isSelected = interest.selected || userId === selectedRecipientId;
          const isBusy = Boolean(busyAction);
          const isSelecting = busyAction === `select:${userId}`;

          return (
            <Card key={interest.id}>
              <div className="giveaway-interest-list__row">
                <div className="giveaway-interest-list__person">
                  <strong>{user.display_name || `Interested person #${userId}`}</strong>

                  {user.area && <p>{user.area}</p>}
                  {interest.note && <p>{interest.note}</p>}
                </div>

                {isSelected ? (
                  <Badge variant="success">Selected</Badge>
                ) : (
                  <Badge variant="giveaway">Interested</Badge>
                )}
              </div>

              {isSelected ? (
                <div className="giveaway-interest-list__actions">
                  <Button type="button" disabled={isBusy} onClick={onHandover}>
                    {busyAction === "handover" ? "Loading..." : "Mark as given"}
                  </Button>

                  <Button
                    type="button"
                    variant="secondary"
                    disabled={isBusy}
                    onClick={onCancelSelection}
                  >
                    {busyAction === "cancel" ? "Loading..." : "Cancel selection"}
                  </Button>
                </div>
              ) : (
                <div className="giveaway-interest-list__actions">
                  <Button
                    type="button"
                    disabled={isBusy}
                    onClick={() => onSelectRecipient(userId)}
                  >
                    {isSelecting ? "Loading..." : "Choose"}
                  </Button>
                </div>
              )}
            </Card>
          );
        })}
      </div>
    </div>
  );
}
