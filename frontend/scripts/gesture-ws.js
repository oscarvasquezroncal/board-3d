export function connectGestureWs(figure, { onStatus, onEvent } = {}) {
  const url = `ws://${location.host}/ws/gestures`;
  let socket;
  let closed = false;
  let retryDelay = 500;
  const pending = [];

  function flush() {
    if (!socket || socket.readyState !== WebSocket.OPEN) return;
    while (pending.length) {
      socket.send(pending.shift());
    }
  }

  function open() {
    if (closed) return;
    onStatus?.('connecting');
    socket = new WebSocket(url);

    socket.onopen = () => {
      retryDelay = 500;
      onStatus?.('connected');
      flush();
    };

    socket.onmessage = (msg) => {
      try {
        const event = JSON.parse(msg.data);
        if (event && typeof event.type === 'string') {
          if (event.type === 'shape_recognized') {
            figure.apply(event);
          }
          onEvent?.(event);
        }
      } catch (err) {
        console.warn('gesture-ws | parse error', err);
      }
    };

    socket.onclose = () => {
      onStatus?.('disconnected');
      if (closed) return;
      setTimeout(open, retryDelay);
      retryDelay = Math.min(retryDelay * 2, 5000);
    };

    socket.onerror = () => {
      try { socket.close(); } catch (_) { void 0; }
    };
  }

  open();

  return {
    send(event) {
      const text = JSON.stringify(event);
      if (socket && socket.readyState === WebSocket.OPEN) {
        socket.send(text);
      } else {
        pending.push(text);
      }
    },
    close() {
      closed = true;
      if (socket) {
        try { socket.close(); } catch (_) { void 0; }
      }
    },
  };
}
