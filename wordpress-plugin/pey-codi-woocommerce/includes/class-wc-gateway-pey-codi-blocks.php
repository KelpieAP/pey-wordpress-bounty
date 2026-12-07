<?php

use Automattic\WooCommerce\Blocks\Payments\Integrations\AbstractPaymentMethodType;

if (!defined('ABSPATH')) {
    exit;
}

final class WC_Gateway_Pey_CoDi_Blocks extends AbstractPaymentMethodType
{
    protected $name = 'pey_codi';

    public function initialize(): void
    {
        $this->settings = get_option('woocommerce_pey_codi_settings', []);
    }

    public function is_active(): bool
    {
        return !empty($this->settings['enabled']) && $this->settings['enabled'] === 'yes';
    }

    public function get_payment_method_script_handles(): array
    {
        wp_register_script(
            'pey-codi-blocks',
            PEY_WC_PLUGIN_URL . 'assets/js/pey-codi-blocks.js',
            ['wc-blocks-registry', 'wp-element', 'wp-html-entities'],
            PEY_WC_PLUGIN_VERSION,
            true
        );
        return ['pey-codi-blocks'];
    }

    public function get_payment_method_data(): array
    {
        return [
            'title'       => $this->settings['title'] ?? 'CoDi® sin comisiones (pey)',
            'description' => $this->settings['description'] ?? 'Paga directo desde tu banco con QR CoDi® o Push celular ($0 comisión).',
            'demoMode'    => ($this->settings['demo_mode'] ?? 'no') === 'yes',
            'supports'    => ['products'],
        ];
    }
}
