//window.addEventListener('load', () => {
setTimeout(() => {
  fetch('/clear-session', { method: 'POST' });
  if (window.location.href.includes('/thanks')) {
    window.location.href = '/index';
  }
}, 5000);
//});