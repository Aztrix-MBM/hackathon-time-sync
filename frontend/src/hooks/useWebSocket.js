import { useEffect, useRef, useState } from "react";

const INITIAL_RETRY_MS = 1000;
const MAX_RETRY_MS = 30000;

function buildWebSocketUrl(teamId, token) {
  const apiBase = import.meta.env.VITE_API_URL;
  if (!apiBase) {
    throw new Error("VITE_API_URL environment variable is not configured");
  }
  const wsBase = apiBase.replace(/^http/i, "ws").replace(/\/+$/, "");
  return `${wsBase}/ws/team/${teamId}?token=${encodeURIComponent(token)}`;
}

/**
 * Subscribe to real-time team updates over WebSocket with exponential backoff reconnect.
 * Stops reconnecting on policy violation (close code 1008) or component unmount.
 */
export function useWebSocket(teamId, onMessage) {
  const [status, setStatus] = useState("disconnected");
  const onMessageRef = useRef(onMessage);

  useEffect(() => {
    onMessageRef.current = onMessage;
  }, [onMessage]);

  useEffect(() => {
    const token = localStorage.getItem("token");
    if (!teamId || !token) {
      setStatus("disconnected");
      return undefined;
    }

    let isUnmounted = false;
    let socket = null;
    let retryTimeout = null;
    let retryDelay = INITIAL_RETRY_MS;

    function connect() {
      if (isUnmounted) return;

      const wsUrl = buildWebSocketUrl(teamId, token);
      socket = new WebSocket(wsUrl);

      socket.onopen = () => {
        if (isUnmounted) {
          socket.close();
          return;
        }
        retryDelay = INITIAL_RETRY_MS;
        setStatus("connected");
      };

      socket.onmessage = (event) => {
        if (isUnmounted) return;
        try {
          const data = JSON.parse(event.data);
          if (onMessageRef.current) {
            onMessageRef.current(data);
          }
        } catch {
          // Ignore non-JSON frames
        }
      };

      socket.onclose = (event) => {
        if (isUnmounted) return;

        // Do not retry on auth/membership policy violation
        if (event.code === 1008) {
          setStatus("disconnected");
          return;
        }

        setStatus("reconnecting");
        retryTimeout = setTimeout(() => {
          retryDelay = Math.min(retryDelay * 2, MAX_RETRY_MS);
          connect();
        }, retryDelay);
      };

      socket.onerror = () => {
        if (socket && socket.readyState === WebSocket.OPEN) {
          socket.close();
        }
      };
    }

    // Defer initial connect by a tick so React StrictMode double-mount cancels cleanly without a warning.
    const initTimeout = setTimeout(connect, 0);

    return () => {
      isUnmounted = true;
      clearTimeout(initTimeout);
      if (retryTimeout) {
        clearTimeout(retryTimeout);
      }
      if (socket && socket.readyState === WebSocket.OPEN) {
        socket.close();
      }
    };
  }, [teamId]);

  return { status };
}
