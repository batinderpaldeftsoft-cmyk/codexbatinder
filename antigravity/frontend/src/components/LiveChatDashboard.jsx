import { useEffect, useState } from "react";

export function LiveChatDashboard({ socket }) {
  const [alerts, setAlerts] = useState([]);

  useEffect(() => {
    if (!socket) {
      return;
    }

    const handler = (payload) => {
      setAlerts((current) => [payload, ...current]);

      if (Notification.permission === "granted") {
        new Notification("Human Required", {
          body: `Session ${payload.sessionId} requires takeover (${payload.reason})`
        });
      }
    };

    socket.on("human_required", handler);

    if (Notification.permission === "default") {
      Notification.requestPermission();
    }

    return () => {
      socket.off("human_required", handler);
    };
  }, [socket]);

  return (
    <section className="live-chat-dashboard">
      <h2>Live Chat Human Hand-off Queue</h2>
      <ul>
        {alerts.map((alert) => (
          <li key={`${alert.sessionId}-${alert.createdAt}`}>
            <strong>{alert.reason}</strong> — Session: {alert.sessionId} at {alert.createdAt}
          </li>
        ))}
      </ul>
    </section>
  );
}
