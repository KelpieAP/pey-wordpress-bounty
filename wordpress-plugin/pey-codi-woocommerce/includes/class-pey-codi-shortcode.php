<?php

if (!defined('ABSPATH')) {
    exit;
}

class Pey_CoDi_Shortcode
{
    public static function register(): void
    {
        add_shortcode('pey_codi_pay', [self::class, 'render']);
    }

    public static function render($atts = []): string
    {
        $atts = shortcode_atts([
            'amount'  => '50.00',
            'concept' => 'Pago CoDi®',
            'demo'    => 'no',
            'button'  => 'Pagar con CoDi® ($0 comisión)',
        ], $atts, 'pey_codi_pay');

        wp_enqueue_script(
            'pey-codi-shortcode',
            PEY_WC_PLUGIN_URL . 'assets/js/pey-codi-shortcode.js',
            [],
            PEY_WC_PLUGIN_VERSION,
            true
        );

        $widget_id = 'pey-sc-' . wp_rand(1000, 99999);
        $rest_url  = esc_url_raw(rest_url('pey-codi/v1/shortcode-charge'));
        $nonce     = wp_create_nonce('wp_rest');
        $amount    = max(0.01, floatval($atts['amount']));

        ob_start();
        ?>
        <div id="<?php echo esc_attr($widget_id); ?>"
             class="pey-codi-shortcode-box"
             data-rest-url="<?php echo esc_attr($rest_url); ?>"
             data-nonce="<?php echo esc_attr($nonce); ?>"
             data-amount="<?php echo esc_attr((string) $amount); ?>"
             data-concept="<?php echo esc_attr($atts['concept']); ?>"
             data-demo="<?php echo esc_attr($atts['demo'] === 'yes' ? '1' : '0'); ?>"
             style="max-width:420px;padding:18px;border:1px solid #cbd5e1;border-radius:12px;background:#fff;font-family:system-ui,sans-serif;">
            <div style="font-weight:700;font-size:16px;margin-bottom:4px;color:#0f172a;">
                <?php echo esc_html($atts['concept']); ?>
            </div>
            <div style="font-size:13px;color:#475569;margin-bottom:12px;">
                Total: <strong>$<?php echo esc_html(number_format($amount, 2)); ?> MXN</strong> · Vía CoDi® + pey ($0 comisión)
            </div>
            <div style="margin-bottom:10px;font-size:13px;">
                <label style="margin-right:12px;">
                    <input type="radio" name="<?php echo esc_attr($widget_id); ?>_method" value="qr" checked /> QR CoDi®
                </label>
                <label>
                    <input type="radio" name="<?php echo esc_attr($widget_id); ?>_method" value="push" /> CoDi® Push
                </label>
            </div>
            <div class="pey-sc-phone-row" style="display:none;margin-bottom:10px;">
                <input type="tel" maxlength="10" placeholder="Celular 10 dígitos (ej. 5512345678)"
                       class="pey-sc-phone"
                       style="width:100%;padding:8px;border:1px solid #cbd5e1;border-radius:8px;box-sizing:border-box;" />
            </div>
            <button type="button" class="pey-sc-pay-btn"
                    style="width:100%;padding:10px 14px;background:#0f172a;color:#fff;border:none;border-radius:8px;font-weight:700;cursor:pointer;">
                <?php echo esc_html($atts['button']); ?>
            </button>
            <div class="pey-sc-result" style="margin-top:12px;text-align:center;font-size:13px;"></div>
        </div>
        <?php
        return (string) ob_get_clean();
    }
}
