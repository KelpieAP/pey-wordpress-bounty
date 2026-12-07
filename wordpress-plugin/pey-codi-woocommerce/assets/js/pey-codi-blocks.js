(function () {
  var wc = window.wc;
  var wp = window.wp;
  if (!wc || !wc.wcBlocksRegistry || !wc.wcSettings || !wp || !wp.element) return;

  var registerPaymentMethod = wc.wcBlocksRegistry.registerPaymentMethod;
  var getSetting = wc.wcSettings.getSetting;
  var createElement = wp.element.createElement;
  var useState = wp.element.useState;
  var useEffect = wp.element.useEffect;

  var settings = getSetting('pey_codi_data', {});
  var labelText = settings.title || 'CoDi® sin comisiones (pey)';

  function PeyCoDiBlockContent(props) {
    var eventRegistration = props.eventRegistration;
    var emitResponse = props.emitResponse;
    var onPaymentSetup = eventRegistration.onPaymentSetup;

    var methodState = useState('qr');
    var method = methodState[0];
    var setMethod = methodState[1];

    var phoneState = useState('');
    var phone = phoneState[0];
    var setPhone = phoneState[1];

    useEffect(
      function () {
        return onPaymentSetup(function () {
          if (method === 'push' && phone.replace(/\D/g, '').length !== 10) {
            return {
              type: emitResponse.responseTypes.ERROR,
              message: 'Ingresa un número celular de 10 dígitos para CoDi® Push.',
            };
          }
          return {
            type: emitResponse.responseTypes.SUCCESS,
            meta: {
              paymentMethodData: {
                pey_codi_method: method,
                pey_codi_phone: phone.replace(/\D/g, '').slice(0, 10),
              },
            },
          };
        });
      },
      [onPaymentSetup, method, phone, emitResponse]
    );

    return createElement(
      'div',
      { style: { padding: '8px 0' } },
      createElement('p', null, settings.description || ''),
      createElement(
        'div',
        { style: { display: 'flex', gap: '16px', marginBottom: '8px' } },
        createElement(
          'label',
          null,
          createElement('input', {
            type: 'radio',
            name: 'pey_codi_blocks_method',
            value: 'qr',
            checked: method === 'qr',
            onChange: function () {
              setMethod('qr');
            },
          }),
          ' QR CoDi®'
        ),
        createElement(
          'label',
          null,
          createElement('input', {
            type: 'radio',
            name: 'pey_codi_blocks_method',
            value: 'push',
            checked: method === 'push',
            onChange: function () {
              setMethod('push');
            },
          }),
          ' CoDi® Push'
        )
      ),
      method === 'push'
        ? createElement('input', {
            type: 'tel',
            maxLength: 10,
            placeholder: 'Celular 10 dígitos (ej. 5512345678)',
            value: phone,
            onChange: function (e) {
              setPhone(e.target.value.replace(/\D/g, '').slice(0, 10));
            },
            style: { width: '100%', maxWidth: '260px', padding: '6px' },
          })
        : null
    );
  }

  registerPaymentMethod({
    name: 'pey_codi',
    label: createElement('span', null, labelText),
    content: createElement(PeyCoDiBlockContent, null),
    edit: createElement(PeyCoDiBlockContent, null),
    canMakePayment: function () {
      return true;
    },
    ariaLabel: labelText,
    supports: {
      features: settings.supports || ['products'],
    },
  });
})();
