<?php
/**
 * Plugin Name:       pey CoDi® para WordPress y WooCommerce
 * Plugin URI:        https://github.com/KelpieAP/pey-wordpress-bounty
 * Description:       Pasarela de pago CoDi® ($0 comisión) para WooCommerce (Checkout Clásico, Checkout Blocks y HPOS) + Shortcode [pey_codi_pay] respaldada por AWS CDK + Lambda (Python 3.12) + API Gateway + DynamoDB.
 * Version:           1.1.0
 * Author:            Kelpie Alcalá
 * License:           MIT
 * Text Domain:       pey-codi-woocommerce
 */

if (!defined('ABSPATH')) {
    exit;
}

define('PEY_WC_PLUGIN_VERSION', '1.1.0');
define('PEY_WC_PLUGIN_DIR', plugin_dir_path(__FILE__));
define('PEY_WC_PLUGIN_URL', plugin_dir_url(__FILE__));

require_once PEY_WC_PLUGIN_DIR . 'includes/class-pey-codi-shortcode.php';

/**
 * Helper to read gateway / standalone plugin settings consistently.
 */
function pey_codi_get_settings(): array
{
    $wc_settings = get_option('woocommerce_pey_codi_settings', []);
    if (is_array($wc_settings) && !empty($wc_settings)) {
        return $wc_settings;
    }
    $standalone = get_option('pey_codi_standalone_settings', []);
    return is_array($standalone) ? $standalone : [];
}

/**
 * Compute HMAC-SHA256 headers matching backend/lambdas/pey_client.py::verify_wp_signature.
 */
function pey_codi_sign_request_headers(string $raw_body, string $secret): array
{
    $ts  = (string) time();
    $sig = hash_hmac('sha256', $ts . '.' . $raw_body, $secret);
    return [
        'Content-Type'       => 'application/json',
        'X-Pey-Wp-Timestamp' => $ts,
        'X-Pey-Wp-Signature' => $sig,
    ];
}

/**
 * Allow safe inline <svg> rendering for locally generated QR codes.
 */
function pey_codi_kses_svg(string $svg): string
{
    return wp_kses($svg, [
        'svg'  => [
            'xmlns'   => true,
            'viewbox' => true,
            'width'   => true,
            'height'  => true,
            'class'   => true,
            'style'   => true,
        ],
        'path' => [
            'd'            => true,
            'fill'         => true,
            'stroke'       => true,
            'stroke-width' => true,
            'transform'    => true,
            'class'        => true,
        ],
        'rect' => [
            'x'      => true,
            'y'      => true,
            'width'  => true,
            'height' => true,
            'fill'   => true,
        ],
    ]);
}

add_action('init', ['Pey_CoDi_Shortcode', 'register']);

/**
 * Standalone Settings -> pey CoDi® page so WordPress sites without WooCommerce can use [pey_codi_pay].
 */
add_action('admin_menu', function () {
    add_options_page(
        'pey CoDi® (AWS Lambda)',
        'pey CoDi®',
        'manage_options',
        'pey-codi-settings',
        function () {
            if (!current_user_can('manage_options')) {
                return;
            }
            if (isset($_POST['pey_codi_save_standalone']) && check_admin_referer('pey_codi_standalone_nonce')) {
                $next = [
                    'api_base_url'    => esc_url_raw(trim((string) ($_POST['api_base_url'] ?? ''))),
                    'callback_secret' => sanitize_text_field((string) ($_POST['callback_secret'] ?? '')),
                    'demo_mode'       => !empty($_POST['demo_mode']) ? 'yes' : 'no',
                ];
                update_option('pey_codi_standalone_settings', $next);
                echo '<div class="notice notice-success"><p>Configuración de pey CoDi® guardada.</p></div>';
            }
            $s = pey_codi_get_settings();
            ?>
            <div class="wrap">
                <h1>pey CoDi® para WordPress (Shortcode <code>[pey_codi_pay]</code>)</h1>
                <p>Si usas WooCommerce, también puedes configurar estos mismos valores en <strong>WooCommerce → Ajustes → Pagos</strong>.</p>
                <form method="post">
                    <?php wp_nonce_field('pey_codi_standalone_nonce'); ?>
                    <table class="form-table">
                        <tr>
                            <th><label for="pey_api_base_url">URL API Gateway (AWS CDK)</label></th>
                            <td><input id="pey_api_base_url" name="api_base_url" type="url" class="regular-text" value="<?php echo esc_attr((string) ($s['api_base_url'] ?? '')); ?>" /></td>
                        </tr>
                        <tr>
                            <th><label for="pey_callback_secret">Secreto HMAC (WP_CALLBACK_SECRET)</label></th>
                            <td><input id="pey_callback_secret" name="callback_secret" type="password" class="regular-text" value="<?php echo esc_attr((string) ($s['callback_secret'] ?? '')); ?>" /></td>
                        </tr>
                        <tr>
                            <th>Modo Demo ($0.01 MXN)</th>
                            <td><label><input type="checkbox" name="demo_mode" value="1" <?php checked(($s['demo_mode'] ?? 'no') === 'yes'); ?> /> Cobrar $0.01 MXN para pruebas</label></td>
                        </tr>
                    </table>
                    <p><button type="submit" name="pey_codi_save_standalone" class="button button-primary">Guardar cambios</button></p>
                </form>
            </div>
            <?php
        }
    );
});

add_action('before_woocommerce_init', function () {
    if (class_exists(\Automattic\WooCommerce\Utilities\FeaturesUtil::class)) {
        \Automattic\WooCommerce\Utilities\FeaturesUtil::declare_compatibility('custom_order_tables', __FILE__, true);
        \Automattic\WooCommerce\Utilities\FeaturesUtil::declare_compatibility('cart_checkout_blocks', __FILE__, true);
    }
});

add_action('plugins_loaded', function () {
    if (!class_exists('WC_Payment_Gateway')) {
        return;
    }
    require_once PEY_WC_PLUGIN_DIR . 'includes/class-wc-gateway-pey-codi.php';

    add_filter('woocommerce_payment_gateways', function ($gateways) {
        $gateways[] = 'WC_Gateway_Pey_CoDi';
        return $gateways;
    });
});

add_action('woocommerce_blocks_loaded', function () {
    if (!class_exists(\Automattic\WooCommerce\Blocks\Payments\Integrations\AbstractPaymentMethodType::class)) {
        return;
    }
    require_once PEY_WC_PLUGIN_DIR . 'includes/class-wc-gateway-pey-codi-blocks.php';

    add_action(
        'woocommerce_blocks_payment_method_type_registration',
        function (\Automattic\WooCommerce\Blocks\Payments\PaymentMethodRegistry $payment_method_registry) {
            $payment_method_registry->register(new WC_Gateway_Pey_CoDi_Blocks());
        }
    );
});

/**
 * WooCommerce Order Metabox (Classic & HPOS) showing CoDi® status + manual sync button.
 */
add_action('add_meta_boxes', function () {
    if (!function_exists('wc_get_order')) {
        return;
    }
    $screens = ['shop_order', 'woocommerce_page_wc-orders'];
    foreach ($screens as $screen) {
        add_meta_box(
            'pey-codi-order-metabox',
            'CoDi® vía pey (AWS Lambda)',
            'pey_codi_render_order_metabox',
            $screen,
            'side',
            'high'
        );
    }
});

function pey_codi_render_order_metabox($post_or_order): void
{
    $order = ($post_or_order instanceof \WC_Order) ? $post_or_order : wc_get_order($post_or_order->ID ?? 0);
    if (!$order || $order->get_payment_method() !== 'pey_codi') {
        echo '<p style="margin:0;color:#64748b;">Esta orden no usó CoDi® (pey).</p>';
        return;
    }

    $order_ref = (string) $order->get_meta('_pey_order_ref');
    $pey_ref   = (string) $order->get_meta('_pey_ref');
    $method    = strtoupper((string) $order->get_meta('_pey_method'));
    $status    = (string) $order->get_meta('_pey_codi_status');
    $charged   = (string) $order->get_meta('_pey_charged_mxn');

    echo '<div style="font-size:12px;line-height:1.5;">';
    echo '<p><strong>Estado CoDi®:</strong> ' . esc_html($status ?: 'PENDING') . '</p>';
    echo '<p><strong>Método:</strong> ' . esc_html($method ?: 'QR') . '</p>';
    echo '<p><strong>Monto cobrado:</strong> $' . esc_html(number_format((float) $charged, 2)) . ' MXN</p>';
    echo '<p><strong>Order Ref:</strong> <code>' . esc_html($order_ref ?: '-') . '</code></p>';
    echo '<p><strong>Referencia pey:</strong> <code>' . esc_html($pey_ref ?: '-') . '</code></p>';

    if (!$order->is_paid() && $order_ref) {
        $rest_url = esc_url_raw(rest_url('pey-codi/v1/check-order/' . $order->get_id()));
        $nonce    = wp_create_nonce('wp_rest');
        echo '<button type="button" class="button button-secondary" id="pey-codi-check-order-btn" style="width:100%;margin-top:6px;">Verificar pago ahora</button>';
        echo '<p id="pey-codi-check-order-msg" style="margin-top:6px;"></p>';
        echo '<script>
        (function(){
            var btn = document.getElementById("pey-codi-check-order-btn");
            if(!btn) return;
            btn.addEventListener("click", function(){
                var msg = document.getElementById("pey-codi-check-order-msg");
                btn.disabled = true;
                msg.textContent = "Consultando AWS Lambda...";
                fetch(' . wp_json_encode($rest_url) . ', {
                    method: "POST",
                    headers: { "X-WP-Nonce": ' . wp_json_encode($nonce) . ' }
                }).then(function(r){ return r.json(); }).then(function(d){
                    if(d && d.status === "PAID"){
                        msg.textContent = "Pago confirmado. Recargando...";
                        window.location.reload();
                    } else {
                        msg.textContent = "Estado actual: " + (d.status || d.error || "PENDING");
                        btn.disabled = false;
                    }
                }).catch(function(){
                    msg.textContent = "Error consultando estado.";
                    btn.disabled = false;
                });
            });
        })();
        </script>';
    }
    echo '</div>';
}

/**
 * REST routes under /wp-json/pey-codi/v1/...
 */
add_action('rest_api_init', function () {
    // 1. Callback signed by AWS Lambda (handle_pey_webhook)
    register_rest_route('pey-codi/v1', '/confirm', [
        'methods'             => 'POST',
        'permission_callback' => '__return_true',
        'callback'            => function (\WP_REST_Request $request) {
            $raw_body = $request->get_body();
            $sig      = (string) $request->get_header('x-pey-wp-signature');

            $settings = pey_codi_get_settings();
            $secret   = (string) ($settings['callback_secret'] ?? 'change-me-wp-secret');

            $data = json_decode($raw_body, true);
            if (!is_array($data)) {
                return new \WP_REST_Response(['ok' => false, 'error' => 'Invalid JSON'], 400);
            }

            $expected = hash_hmac('sha256', $raw_body, $secret);
            if (!$sig || !hash_equals($expected, $sig)) {
                return new \WP_REST_Response(['ok' => false, 'error' => 'Invalid callback signature'], 401);
            }

            if (function_exists('wc_get_order')) {
                $order_id = absint($data['orderId'] ?? 0);
                $order    = wc_get_order($order_id);
                if ($order) {
                    if (!$order->is_paid() && strtoupper((string) ($data['status'] ?? '')) === 'PAID') {
                        $pey_ref = sanitize_text_field((string) ($data['peyRef'] ?? ''));
                        $order->payment_complete($pey_ref);
                        $order->add_order_note(sprintf('Pago CoDi® confirmado vía pey (AWS Lambda Webhook). Ref: %s', $pey_ref));
                        $order->update_meta_data('_pey_codi_status', 'PAID');
                        $order->save();
                    }
                    return new \WP_REST_Response(['ok' => true, 'orderId' => $order_id], 200);
                }
            }

            return new \WP_REST_Response(['ok' => true, 'orderRef' => $data['orderRef'] ?? null], 200);
        },
    ]);

    // 2. Admin 1-click AWS API Gateway connection test
    register_rest_route('pey-codi/v1', '/test-connection', [
        'methods'             => 'POST',
        'permission_callback' => function () {
            return current_user_can('manage_woocommerce') || current_user_can('manage_options');
        },
        'callback'            => function () {
            $settings = pey_codi_get_settings();
            $api_base = rtrim((string) ($settings['api_base_url'] ?? ''), '/');
            $secret   = (string) ($settings['callback_secret'] ?? 'change-me-wp-secret');

            if (!$api_base) {
                return new \WP_REST_Response(['ok' => false, 'error' => 'Configura primero la URL de API Gateway'], 400);
            }

            $resp = wp_remote_get($api_base . '/health', [
                'timeout' => 10,
                'headers' => ['X-Pey-Wp-Secret' => $secret],
            ]);
            if (is_wp_error($resp)) {
                return new \WP_REST_Response(['ok' => false, 'error' => $resp->get_error_message()], 502);
            }

            $body = json_decode(wp_remote_retrieve_body($resp), true);
            if (!is_array($body)) {
                return new \WP_REST_Response(['ok' => false, 'error' => 'Respuesta inválida de API Gateway'], 502);
            }

            return new \WP_REST_Response($body, wp_remote_retrieve_response_code($resp));
        },
    ]);

    // 3. Admin manual sync check on a specific WooCommerce order
    register_rest_route('pey-codi/v1', '/check-order/(?P<id>\d+)', [
        'methods'             => 'POST',
        'permission_callback' => function () {
            return current_user_can('manage_woocommerce') || current_user_can('manage_options');
        },
        'callback'            => function (\WP_REST_Request $request) {
            if (!function_exists('wc_get_order')) {
                return new \WP_REST_Response(['error' => 'WooCommerce not active'], 400);
            }
            $order = wc_get_order(absint($request['id']));
            if (!$order) {
                return new \WP_REST_Response(['error' => 'Orden no encontrada'], 404);
            }
            $order_ref = (string) $order->get_meta('_pey_order_ref');
            $settings  = pey_codi_get_settings();
            $api_base  = rtrim((string) ($settings['api_base_url'] ?? ''), '/');
            if (!$api_base || !$order_ref) {
                return new \WP_REST_Response(['error' => 'Falta API URL u orderRef'], 400);
            }

            $resp = wp_remote_get($api_base . '/charges/' . rawurlencode($order_ref), ['timeout' => 10]);
            if (is_wp_error($resp)) {
                return new \WP_REST_Response(['error' => $resp->get_error_message()], 502);
            }
            $data = json_decode(wp_remote_retrieve_body($resp), true);
            if (is_array($data) && strtoupper((string) ($data['status'] ?? '')) === 'PAID' && !$order->is_paid()) {
                $pey_ref = sanitize_text_field((string) ($data['peyRef'] ?? ''));
                $order->payment_complete($pey_ref);
                $order->add_order_note('Pago CoDi® verificado manualmente desde AWS Lambda.');
                $order->update_meta_data('_pey_codi_status', 'PAID');
                $order->save();
            }

            return new \WP_REST_Response(is_array($data) ? $data : ['status' => 'UNKNOWN'], 200);
        },
    ]);

    // 3b. Customer thank-you page sync verified by WooCommerce order_key (helps localhost/firewalled stores)
    register_rest_route('pey-codi/v1', '/sync-order/(?P<id>\d+)', [
        'methods'             => 'POST',
        'permission_callback' => '__return_true',
        'callback'            => function (\WP_REST_Request $request) {
            if (!function_exists('wc_get_order')) {
                return new \WP_REST_Response(['error' => 'WooCommerce not active'], 400);
            }
            $order = wc_get_order(absint($request['id']));
            $key   = sanitize_text_field((string) ($request->get_param('key') ?? ''));
            if (!$order || !$key || !hash_equals((string) $order->get_order_key(), $key)) {
                return new \WP_REST_Response(['error' => 'Invalid order key'], 403);
            }
            $order_ref = (string) $order->get_meta('_pey_order_ref');
            $settings  = pey_codi_get_settings();
            $api_base  = rtrim((string) ($settings['api_base_url'] ?? ''), '/');
            if (!$api_base || !$order_ref) {
                return new \WP_REST_Response(['error' => 'Falta API URL u orderRef'], 400);
            }

            $resp = wp_remote_get($api_base . '/charges/' . rawurlencode($order_ref), ['timeout' => 10]);
            if (is_wp_error($resp)) {
                return new \WP_REST_Response(['error' => $resp->get_error_message()], 502);
            }
            $data = json_decode(wp_remote_retrieve_body($resp), true);
            if (is_array($data) && strtoupper((string) ($data['status'] ?? '')) === 'PAID' && !$order->is_paid()) {
                $pey_ref = sanitize_text_field((string) ($data['peyRef'] ?? ''));
                $order->payment_complete($pey_ref);
                $order->add_order_note('Pago CoDi® sincronizado al instante desde la página de confirmación.');
                $order->update_meta_data('_pey_codi_status', 'PAID');
                $order->save();
            }

            return new \WP_REST_Response(['ok' => true, 'paid' => $order->is_paid(), 'status' => $data['status'] ?? 'PENDING'], 200);
        },
    ]);

    // 4. Server-signed endpoint for [pey_codi_pay] standalone WordPress shortcode
    register_rest_route('pey-codi/v1', '/shortcode-charge', [
        'methods'             => 'POST',
        'permission_callback' => function (\WP_REST_Request $request) {
            return (bool) wp_verify_nonce((string) $request->get_header('x-wp-nonce'), 'wp_rest');
        },
        'callback'            => function (\WP_REST_Request $request) {
            $settings = pey_codi_get_settings();
            $api_base = rtrim((string) ($settings['api_base_url'] ?? ''), '/');
            $secret   = (string) ($settings['callback_secret'] ?? 'change-me-wp-secret');

            if (!$api_base) {
                return new \WP_REST_Response(['error' => 'Falta configurar la URL de API Gateway de pey'], 400);
            }

            $params  = $request->get_json_params() ?: [];
            $amount  = floatval($params['amount'] ?? 0);
            $concept = sanitize_text_field((string) ($params['concept'] ?? 'Pago WordPress CoDi'));
            $method  = ($params['paymentMethod'] ?? 'qr') === 'push' ? 'push' : 'qr';
            $phone   = preg_replace('/\D+/', '', sanitize_text_field((string) ($params['phoneNumber'] ?? '')));
            $demo    = !empty($params['demoMode']) || (($settings['demo_mode'] ?? 'no') === 'yes');

            if ($amount <= 0) {
                return new \WP_REST_Response(['error' => 'El monto debe ser mayor a 0'], 400);
            }

            $payload = [
                'source'        => 'shortcode',
                'concept'       => $concept,
                'amount'        => $amount,
                'demoMode'      => $demo,
                'paymentMethod' => $method,
                'phoneNumber'   => $phone,
                'storeUrl'      => home_url('/'),
                'callbackUrl'   => rest_url('pey-codi/v1/confirm'),
            ];
            $raw_body = wp_json_encode($payload);

            $resp = wp_remote_post($api_base . '/charges', [
                'timeout' => 15,
                'headers' => pey_codi_sign_request_headers((string) $raw_body, $secret),
                'body'    => $raw_body,
            ]);
            if (is_wp_error($resp)) {
                return new \WP_REST_Response(['error' => $resp->get_error_message()], 502);
            }

            $data = json_decode(wp_remote_retrieve_body($resp), true);
            $data['apiBaseUrl'] = $api_base;
            return new \WP_REST_Response($data, wp_remote_retrieve_response_code($resp));
        },
    ]);
});
