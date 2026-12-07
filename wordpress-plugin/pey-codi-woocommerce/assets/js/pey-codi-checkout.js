(function () {
  var box = document.getElementById('pey-codi-payment-box');
  if (!box) return;

  var apiBase = box.getAttribute('data-api-base');
  var orderRef = box.getAttribute('data-order-ref');
  if (!apiBase || !orderRef) return;

  var statusEl = document.getElementById('pey-codi-status-text');
  var timer = setInterval(function () {
    fetch(apiBase.replace(/\/+$/, '') + '/charges/' + encodeURIComponent(orderRef))
      .then(function (r) {
        return r.json();
      })
      .then(function (data) {
        if (data && data.status === 'PAID') {
          clearInterval(timer);
          if (statusEl) {
            statusEl.textContent = '¡Pago CoDi® confirmado! Actualizando tu pedido...';
            statusEl.style.color = '#059669';
          }
          setTimeout(function () {
            window.location.reload();
          }, 900);
        }
      })
      .catch(function () {});
  }, 3000);
})();
