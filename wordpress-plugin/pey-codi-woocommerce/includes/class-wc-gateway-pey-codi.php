<?php

if (!defined('ABSPATH')) {
    exit;
}

class WC_Gateway_Pey_CoDi extends WC_Payment_Gateway
{
    public string $api_base_url = '';
    public string $callback_secret = '';
    public string $demo_mode = 'no';

    public function __construct()
    {
        $this->id                 = 'pey_codi';
        $this->icon               = '';
        $this->has_fields         = true;
        $this->method_title       = 'CoDi® sin comisiones (pey)';
        $this->method_description = 'Cobra al instante con QR CoDi® o CoDi® Push usando tu backend serverless AWS CDK + Python Lambda + DynamoDB conectado a pey.';

        $this->supports = ['products'];

        $this->init_form_fields();
        $this->init_settings();

        $this->title           = $this->get_option('title', 'CoDi® sin comisiones (pey)');
        $this->description     = $this->get_option('description', 'Paga directo desde tu app bancaria con QR CoDi® o Push celular en segundos.');
        $this->api_base_url    = rtrim((string) $this->get_option('api_base_url', ''), '/');
        $this->callback_secret = (string) $this->get_option('callback_secret', 'change-me-wp-secret');
        $this->demo_mode       = (string) $this->get_option('demo_mode', 'no');

        add_action('woocommerce_update_options_payment_gateways_' . $this->id, [$this, 'process_admin_options']);
        add_action('woocommerce_thankyou_' . $this->id, [$this, 'thankyou_page']);
    }

    public function init_form_fields(): void
    {
        $this->form_fields = [
            'enabled' => [
                'title'   => 'Habilitar / Deshabilitar',
                'type'    => 'checkbox',
                'label'   => 'Habilitar CoDi® vía pey en el checkout',
                'default' => 'yes',
            ],
            'title' => [
                'title'   => 'Título en Checkout',
                'type'    => 'text',
                'default' => 'CoDi® sin comisiones (pey)',
            ],
            'description' => [
                'title'   => 'Descripción para el cliente',
                'type'    => 'textarea',
                'default' => 'Paga directo desde tu banco mexicano con QR CoDi® o notificación Push al instante ($0 comisión).',
            ],
            'api_base_url' => [
                'title'       => 'URL de API Gateway (AWS CDK)',
                'type'        => 'url',
                'description' => 'Output ApiBaseUrl generado por `cdk deploy`, por ejemplo: https://abc123.execute-api.us-east-1.amazonaws.com/prod',
                'default'     => '',
            ],
            'callback_secret' => [
                'title'       => 'Secreto compartido WP Callback (HMAC)',
                'type'        => 'password',
                'description' => 'Debe coincidir con WP_CALLBACK_SECRET configurado en tu stack de AWS CDK (autentica cobros y callbacks).',
                'default'     => 'change-me-wp-secret',
            ],
            'demo_mode' => [
                'title'   => 'Modo Demo ($0.01 MXN)',
                'type'    => 'checkbox',
                'label'   => 'Cobrar $0.01 MXN en lugar del total del carrito (ideal para pruebas en vivo)',
                'default' => 'no',
            ],
        ];
    }

    public function admin_options(): void
    {
        parent::admin_options();
        $test_url = esc_url_raw(rest_url('pey-codi/v1/test-connection'));
        $nonce    = wp_create_nonce('wp_rest');
        ?>
        <div style="margin-top:18px;padding:16px;background:#fff;border:1px solid #cbd5e1;border-radius:8px;max-width:700px;">
            <h3 style="margin-top:0;">Diagnóstico AWS API Gateway + Lambda (Python)</h3>
            <p style="margin-bottom:10px;">Guarda los cambios arriba y verifica en 1 clic que WordPress puede autenticarse con tu backend serverless:</p>
            <button type="button" class="button button-secondary" id="pey-codi-test-conn-btn">Probar conexión con AWS API Gateway</button>
            <pre id="pey-codi-test-conn-out" style="display:none;margin-top:12px;padding:10px;background:#0f172a;color:#e2e8f0;border-radius:6px;overflow:auto;"></pre>
        </div>
        <script>
        (function(){
            var btn = document.getElementById('pey-codi-test-conn-btn');
            var out = document.getElementById('pey-codi-test-conn-out');
            if(!btn || !out) return;
            btn.addEventListener('click', function(){
                btn.disabled = true;
                out.style.display = 'block';
                out.textContent = 'Conectando con AWS API Gateway /health...';
                fetch(<?php echo wp_json_encode($test_url); ?>, {
                    method: 'POST',
                    headers: { 'X-WP-Nonce': <?php echo wp_json_encode($nonce); ?> }
                }).then(function(r){ return r.json(); }).then(function(data){
                    out.textContent = JSON.stringify(data, null, 2);
                    btn.disabled = false;
                }).catch(function(err){
                    out.textContent = 'Error: ' + err;
                    btn.disabled = false;
                });
            });
        })();
        </script>
        <?php
    }

    public function payment_fields(): void
    {
        if ($this->description) {
            echo '<p>' . esc_html($this->description) . '</p>';
        }
        ?>
        <fieldset id="wc-pey-codi-form" style="border:1px solid #e2e8f0;padding:12px;border-radius:8px;margin-top:8px;">
            <p style="margin:0 0 8px;">
                <label><input type="radio" name="pey_codi_method" value="qr" checked /> <strong>QR CoDi®</strong> (escanea desde tu app bancaria)</label><br />
                <label><input type="radio" name="pey_codi_method" value="push" /> <strong>CoDi® Push</strong> (recibe notificación en tu celular)</label>
            </p>
            <p id="pey-codi-phone-wrap" style="margin:8px 0 0;">
                <label for="pey_codi_phone">Celular CoDi® (10 dígitos, solo si eliges Push):</label><br />
                <input id="pey_codi_phone" name="pey_codi_phone" type="tel" maxlength="10" placeholder="5512345678" style="width:100%;max-width:240px;padding:6px;" />
            </p>
        </fieldset>
        <?php
    }

    public function process_payment($order_id)
    {
        $order = wc_get_order($order_id);
        if (!$order) {
            wc_add_notice('Orden no encontrada.', 'error');
            return ['result' => 'fail'];
        }

        if (empty($this->api_base_url)) {
            wc_add_notice('Falta configurar la URL de API Gateway de pey en WooCommerce.', 'error');
            return ['result' => 'fail'];
        }

        $method = isset($_POST['pey_codi_method']) && $_POST['pey_codi_method'] === 'push' ? 'push' : 'qr';
        $phone  = isset($_POST['pey_codi_phone']) ? preg_replace('/\D+/', '', sanitize_text_field((string) $_POST['pey_codi_phone'])) : '';

        if ($method === 'push' && strlen((string) $phone) !== 10) {
            wc_add_notice('Ingresa un número celular de 10 dígitos para CoDi® Push.', 'error');
            return ['result' => 'fail'];
        }

        $payload = [
            'source'        => 'woocommerce',
            'orderId'       => (string) $order->get_id(),
            'amount'        => (float) $order->get_total(),
            'demoMode'      => $this->demo_mode === 'yes',
            'paymentMethod' => $method,
            'phoneNumber'   => $phone,
            'storeUrl'      => home_url('/'),
            'callbackUrl'   => rest_url('pey-codi/v1/confirm'),
        ];
        $raw_body = (string) wp_json_encode($payload);

        $response = wp_remote_post($this->api_base_url . '/charges', [
            'timeout' => 15,
            'headers' => pey_codi_sign_request_headers($raw_body, $this->callback_secret),
            'body'    => $raw_body,
        ]);

        if (is_wp_error($response)) {
            wc_add_notice('Error de conexión con AWS pey Lambda: ' . $response->get_error_message(), 'error');
            return ['result' => 'fail'];
        }

        $code = wp_remote_retrieve_response_code($response);
        $data = json_decode(wp_remote_retrieve_body($response), true);
        if ($code >= 400 || empty($data['orderRef'])) {
            $err = is_array($data) && !empty($data['error']) ? $data['error'] : 'No se pudo crear el cobro CoDi®';
            wc_add_notice(esc_html((string) $err), 'error');
            return ['result' => 'fail'];
        }

        $order->update_meta_data('_pey_order_ref', sanitize_text_field((string) $data['orderRef']));
        $order->update_meta_data('_pey_ref', sanitize_text_field((string) ($data['peyRef'] ?? '')));
        $order->update_meta_data('_pey_method', $method);
        $order->update_meta_data('_pey_qr_string', (string) ($data['qrString'] ?? ''));
        $order->update_meta_data('_pey_qr_svg', (string) ($data['qrSvg'] ?? ''));
        $order->update_meta_data('_pey_charged_mxn', (string) ($data['chargedAmountMxn'] ?? $order->get_total()));
        $order->update_meta_data('_pey_codi_status', 'PENDING');
        $order->update_status('on-hold', 'Esperando confirmación de pago CoDi® vía pey.');
        $order->save();

        WC()->cart->empty_cart();

        return [
            'result'   => 'success',
            'redirect' => $this->get_return_url($order),
        ];
    }

    public function thankyou_page($order_id): void
    {
        $order = wc_get_order($order_id);
        if (!$order) {
            return;
        }

        if ($order->is_paid()) {
            echo '<div style="padding:16px;border-radius:10px;background:#ecfdf5;border:1px solid #6ee7b7;margin:16px 0;">';
            echo '<h3 style="margin:0 0 6px;color:#065f46;">¡Pago CoDi® confirmado!</h3>';
            echo '<p style="margin:0;color:#047857;">Tu pedido #' . esc_html((string) $order->get_id()) . ' fue liquidado al instante vía pey ($0 comisión).</p>';
            echo '</div>';
            return;
        }

        $order_ref   = (string) $order->get_meta('_pey_order_ref');
        $method      = (string) $order->get_meta('_pey_method');
        $qr_string   = (string) $order->get_meta('_pey_qr_string');
        $qr_svg      = (string) $order->get_meta('_pey_qr_svg');
        $charged_mxn = (string) $order->get_meta('_pey_charged_mxn');

        wp_enqueue_script(
            'pey-codi-checkout',
            PEY_WC_PLUGIN_URL . 'assets/js/pey-codi-checkout.js',
            [],
            PEY_WC_PLUGIN_VERSION,
            true
        );

        $sync_url = esc_url_raw(rest_url('pey-codi/v1/sync-order/' . $order->get_id() . '?key=' . rawurlencode((string) $order->get_order_key())));

        echo '<div id="pey-codi-payment-box" data-api-base="' . esc_attr($this->api_base_url) . '" data-order-ref="' . esc_attr($order_ref) . '" data-sync-url="' . esc_attr($sync_url) . '" style="padding:20px;border-radius:12px;border:1px solid #cbd5e1;background:#ffffff;margin:16px 0;text-align:center;">';
        echo '<h3 style="margin:0 0 8px;">Completa tu pago con CoDi® ($' . esc_html(number_format((float) $charged_mxn, 2)) . ' MXN)</h3>';

        if ($method === 'qr') {
            echo '<p>Escanea este código QR desde tu app bancaria mexicana (generado localmente sin terceros):</p>';
            if ($qr_svg !== '') {
                echo '<style>#pey-codi-payment-box svg{display:block;width:100%;height:auto;}</style>';
                echo '<div style="display:inline-block;width:240px;max-width:100%;padding:12px;border:2px solid #0f172a;border-radius:12px;background:#ffffff;">' . pey_codi_kses_svg($qr_svg) . '</div>';
            } elseif ($qr_string !== '') {
                echo '<pre style="max-width:340px;margin:10px auto;padding:10px;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;overflow:auto;font-size:11px;">' . esc_html($qr_string) . '</pre>';
            }
        } else {
            echo '<p>Revisa la notificación <strong>CoDi® Push</strong> en tu app bancaria y autoriza el cobro.</p>';
        }

        echo '<p id="pey-codi-status-text" style="margin-top:12px;font-weight:600;color:#0284c7;">Esperando confirmación en tiempo real vía AWS Lambda + pey...</p>';
        echo '</div>';
    }
}
