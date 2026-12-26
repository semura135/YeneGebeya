import { act, render, screen } from "@testing-library/react";

import { usePolling } from "../usePolling";

function Probe({ task, interval = 1000 }) {
  const { failures, reconnecting } = usePolling(task, interval);
  return (
    <p>
      {failures} {reconnecting ? "Reconnecting..." : "ok"}
    </p>
  );
}

async function tick(ms) {
  await act(async () => {
    jest.advanceTimersByTime(ms);
  });
}

describe("usePolling", () => {
  beforeEach(() => jest.useFakeTimers());
  afterEach(() => jest.useRealTimers());

  it("runs immediately and then on every interval", async () => {
    const task = jest.fn().mockResolvedValue();
    render(<Probe task={task} />);
    await tick(0);
    expect(task).toHaveBeenCalledTimes(1);
    await tick(1000);
    expect(task).toHaveBeenCalledTimes(2);
    await tick(1000);
    expect(task).toHaveBeenCalledTimes(3);
  });

  it("retries silently and shows reconnecting after three failures in a row", async () => {
    const task = jest.fn().mockRejectedValue(new Error("down"));
    render(<Probe task={task} />);
    await tick(0);
    await tick(1000);
    expect(screen.getByText(/ok/)).toBeInTheDocument();
    await tick(1000);
    expect(screen.getByText(/Reconnecting/)).toBeInTheDocument();

    task.mockResolvedValue();
    await tick(1000);
    expect(screen.getByText("0 ok")).toBeInTheDocument();
  });

  it("stops polling after unmount", async () => {
    const task = jest.fn().mockResolvedValue();
    const { unmount } = render(<Probe task={task} />);
    await tick(0);
    unmount();
    await tick(5000);
    expect(task).toHaveBeenCalledTimes(1);
  });
});
