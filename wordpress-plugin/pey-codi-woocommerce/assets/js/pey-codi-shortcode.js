(function () {
  var boxes = document.querySelectorAll('.pey-codi-shortcode-box');
  boxes.forEach(function (box) {
    var restUrl = box.getAttribute('data-rest-url');
    var nonce = box.getAttribute('data-nonce');
    var amount = parseFloat(box.getAttribute('data-amount') || '50');
    var concept = box.getAttribute('data-concept') || 'Pago CoDi®';
    var demoMode = box.getAttribute('data-demo') === '1';

    var radios = box.querySelectorAll('input[type="radio"]');
    var phoneRow = box.querySelector('.pey-sc-phone-row');
    var phoneInput = box.querySelector('.pey-sc-phone');
    var btn = box.querySelector('.pey-sc-pay-btn');
    var result = box.querySelector('.pey-sc-result');

    function selectedMethod() {
      var m = 'qr';
      radios.forEach(function (r) {
        if (r.checked) m = r.value;
      });
      return m;
    }

    radios.forEach(function (r) {
      r.addEventListener('change', function () {
        if (phoneRow) {
          phoneRow.style.display = selectedMethod() === 'push' ? 'block' : 'none';
        }
      });
    });

    if (!btn) return;
    btn.addEventListener('click', function () {
      var method = selectedMethod();
      var phone = phoneInput ? phoneInput.value.replace(/\D/g, '') : '';
      if (method === 'push' && phone.length !== 10) {
        if (result) result.textContent = 'Ingresa un número celular de 10 dígitos.';
        return;
      }

      btn.disabled = true;
      if (result) result.textContent = 'Generando cobro CoDi® en AWS Lambda...';

      fetch(restUrl, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-WP-Nonce': nonce,
        },
        body: JSON.stringify({
          amount: amount,
          concept: concept,
          demoMode: demoMode,
          paymentMethod: method,
          phoneNumber: phone,
        }),
      })
        .then(function (r) {
          return r.json();
        })
        .then(function (data) {
          if (!data || !data.orderRef) {
            if (result) result.textContent = (data && data.error) || 'No se pudo crear el cobro.';
            btn.disabled = false;
            return;
          }

          var html = '';
          if (method === 'qr' && data.qrSvg) {
            html +=
              '<div style="display:inline-block;padding:8px;border:2px solid #0f172a;border-radius:10px;background:#fff;">' +
              data.qrSvg +
              '</div>';
          }
          html +=
            '<p class="pey-sc-status" style="margin-top:8px;font-weight:600;color:#0284c7;">Esperando pago CoDi® ($' +
            Number(data.chargedAmountMxn || amount).toFixed(2) +
            ' MXN)...</p>';
          if (result) result.innerHTML = html;

          if (data.apiBaseUrl) {
            var poll = setInterval(function () {
              fetch(data.apiBaseUrl.replace(/\/+$/, '') + '/charges/' + encodeURIComponent(data.orderRef))
                .then(function (r) {
                  return r.json();
                })
                .then(function (st) {
                  if (st && st.status === 'PAID') {
                    clearInterval(poll);
                    var el = box.querySelector('.pey-sc-status');
                    if (el) {
                      el.textContent = '¡Pago CoDi® confirmado!';
                      el.style.color = '#059669';
                    }
                  }
                })
                .catch(function () {});
            }, 3000);
          }
        })
        .catch(function () {
          if (result) result.textContent = 'Error de red.';
          btn.disabled = false;
        });
    });
  });
})();
