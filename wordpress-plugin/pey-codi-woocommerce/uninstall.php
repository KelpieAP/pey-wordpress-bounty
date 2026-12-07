<?php

if (!defined('WP_UNINSTALL_PLUGIN')) {
    exit;
}

delete_option('woocommerce_pey_codi_settings');
delete_option('pey_codi_standalone_settings');
