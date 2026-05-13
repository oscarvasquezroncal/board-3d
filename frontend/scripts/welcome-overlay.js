export function createWelcomeOverlay() {
  const overlay = document.getElementById('welcome-overlay');
  const message = document.getElementById('welcome-message');

  function show() {
    overlay.classList.add('visible');
  }

  function hide() {
    overlay.classList.remove('visible');
  }

  function setPending() {
    overlay.classList.remove('denied');
    message.textContent = 'Requesting camera access...';
    show();
  }

  function setDenied(reasonText) {
    overlay.classList.add('denied');
    const detail = reasonText ? ` (${reasonText})` : '';
    message.textContent =
      `Camera access is required.${detail} Reload and grant permission.`;
    show();
  }

  function setGranted() {
    hide();
  }

  return { setPending, setDenied, setGranted };
}
