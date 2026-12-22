<?php
/**
 * Plugin Name: Memetik Chat
 * Description: Stellt den Memetik-Chat über den Shortcode [memetik] bereit.
 * Version: 1.0.3
 * Requires at least: 6.0
 * Requires PHP: 7.4
 * License: GPL-2.0-or-later
 * Text Domain: memetik-chat
 */

const MEMETIK_CHAT_VERSION = '1.0.3';

if (!defined('ABSPATH')) {
    exit;
}

const MEMETIK_CHAT_OPTION_ENDPOINT = 'memetik_chat_endpoint';
const MEMETIK_CHAT_OPTION_API_KEY = 'memetik_chat_api_key';

add_action('admin_menu', 'memetik_chat_add_settings_page');
add_action('admin_post_memetik_chat_save_settings', 'memetik_chat_save_settings');
add_action('wp_ajax_memetik_chat_test_endpoint', 'memetik_chat_test_endpoint');
add_action('wp_ajax_memetik_chat_send', 'memetik_chat_send');
add_action('wp_ajax_nopriv_memetik_chat_send', 'memetik_chat_send');
add_action('wp_enqueue_scripts', 'memetik_chat_enqueue_assets');
add_shortcode('memetik', 'memetik_chat_shortcode');

function memetik_chat_add_settings_page()
{
    add_options_page(
        'Memetik Chat',
        'Memetik Chat',
        'manage_options',
        'memetik-chat',
        'memetik_chat_render_settings_page'
    );
}

function memetik_chat_admin_notice($message, $type = 'success')
{
    set_transient(
        'memetik_chat_notice_' . get_current_user_id(),
        array('message' => $message, 'type' => $type),
        60
    );
}

function memetik_chat_render_settings_page()
{
    if (!current_user_can('manage_options')) {
        return;
    }

    $notice = get_transient('memetik_chat_notice_' . get_current_user_id());
    if ($notice) {
        delete_transient('memetik_chat_notice_' . get_current_user_id());
        printf(
            '<div class="notice notice-%1$s is-dismissible"><p>%2$s</p></div>',
            esc_attr($notice['type']),
            esc_html($notice['message'])
        );
    }
    ?>
    <div class="wrap">
        <h1><?php esc_html_e('Memetik Chat', 'memetik-chat'); ?></h1>
        <form method="post" action="<?php echo esc_url(admin_url('admin-post.php')); ?>">
            <input type="hidden" name="action" value="memetik_chat_save_settings">
            <?php wp_nonce_field('memetik_chat_save_settings'); ?>
            <table class="form-table" role="presentation">
                <tr>
                    <th scope="row">
                        <label for="memetik-chat-endpoint"><?php esc_html_e('Endpunkt', 'memetik-chat'); ?></label>
                    </th>
                    <td>
                        <input
                            type="url"
                            id="memetik-chat-endpoint"
                            name="endpoint"
                            class="regular-text"
                            value="<?php echo esc_attr(get_option(MEMETIK_CHAT_OPTION_ENDPOINT, '')); ?>"
                            placeholder="https://chat.example.de/memetik"
                            required
                        >
                        <p class="description"><?php esc_html_e('HTTPS-Basis-URL des Services, ohne /health oder /chat.', 'memetik-chat'); ?></p>
                    </td>
                </tr>
                <tr>
                    <th scope="row">
                        <label for="memetik-chat-api-key"><?php esc_html_e('API-Key', 'memetik-chat'); ?></label>
                    </th>
                    <td>
                        <input
                            type="password"
                            id="memetik-chat-api-key"
                            name="api_key"
                            class="regular-text"
                            value=""
                            autocomplete="new-password"
                            placeholder="<?php echo get_option(MEMETIK_CHAT_OPTION_API_KEY) ? esc_attr__('Gespeichert – leer lassen, um ihn beizubehalten', 'memetik-chat') : ''; ?>"
                        >
                        <label>
                            <input type="checkbox" name="clear_api_key" value="1">
                            <?php esc_html_e('Gespeicherten API-Key löschen', 'memetik-chat'); ?>
                        </label>
                    </td>
                </tr>
            </table>
            <?php submit_button(__('Einstellungen speichern', 'memetik-chat')); ?>
        </form>

        <hr>
        <h2><?php esc_html_e('Verbindung prüfen', 'memetik-chat'); ?></h2>
        <p><?php esc_html_e('Prüft den konfigurierten /health-Endpunkt mit HTTPS und API-Key.', 'memetik-chat'); ?></p>
        <button type="button" class="button" id="memetik-chat-test">
            <?php esc_html_e('Prüfen', 'memetik-chat'); ?>
        </button>
        <span id="memetik-chat-test-result" role="status" aria-live="polite"></span>
    </div>
    <?php
    wp_enqueue_script('memetik-chat-admin', plugins_url('assets/admin.js', __FILE__), array(), MEMETIK_CHAT_VERSION, true);
    wp_add_inline_script(
        'memetik-chat-admin',
        'window.MemetikChatAdmin = ' . wp_json_encode(array(
            'ajaxUrl' => admin_url('admin-ajax.php'),
            'nonce' => wp_create_nonce('memetik_chat_test_endpoint'),
            'checking' => __('Prüfe Verbindung …', 'memetik-chat'),
            'success' => __('Verbindung erfolgreich.', 'memetik-chat'),
            'failure' => __('Verbindung fehlgeschlagen. Prüfe Endpunkt, API-Key und HTTPS-Zertifikat.', 'memetik-chat'),
        )) . ';',
        'before'
    );
}

function memetik_chat_validate_endpoint($endpoint)
{
    $endpoint = esc_url_raw(trim($endpoint), array('https'));
    $parts = wp_parse_url($endpoint);

    if (
        !$endpoint
        || !is_array($parts)
        || empty($parts['scheme'])
        || strtolower($parts['scheme']) !== 'https'
        || empty($parts['host'])
        || isset($parts['user'])
        || isset($parts['pass'])
        || isset($parts['query'])
        || isset($parts['fragment'])
    ) {
        return new WP_Error(
            'memetik_invalid_endpoint',
            __('Der Endpunkt muss eine gültige HTTPS-Basis-URL ohne Zugangsdaten, Query oder Fragment sein.', 'memetik-chat')
        );
    }

    return untrailingslashit($endpoint);
}

function memetik_chat_save_settings()
{
    if (!current_user_can('manage_options')) {
        wp_die(esc_html__('Keine Berechtigung.', 'memetik-chat'), 403);
    }
    check_admin_referer('memetik_chat_save_settings');

    $endpoint_input = isset($_POST['endpoint']) ? wp_unslash($_POST['endpoint']) : '';
    $endpoint = memetik_chat_validate_endpoint($endpoint_input);
    if (is_wp_error($endpoint)) {
        memetik_chat_admin_notice($endpoint->get_error_message(), 'error');
        wp_safe_redirect(admin_url('options-general.php?page=memetik-chat'));
        exit;
    }

    update_option(MEMETIK_CHAT_OPTION_ENDPOINT, $endpoint, false);

    if (!empty($_POST['clear_api_key'])) {
        delete_option(MEMETIK_CHAT_OPTION_API_KEY);
    } elseif (isset($_POST['api_key']) && trim(wp_unslash($_POST['api_key'])) !== '') {
        update_option(
            MEMETIK_CHAT_OPTION_API_KEY,
            trim(sanitize_text_field(wp_unslash($_POST['api_key']))),
            false
        );
    }

    memetik_chat_admin_notice(__('Einstellungen gespeichert.', 'memetik-chat'));
    wp_safe_redirect(admin_url('options-general.php?page=memetik-chat'));
    exit;
}

function memetik_chat_service_url($path)
{
    $endpoint = get_option(MEMETIK_CHAT_OPTION_ENDPOINT, '');
    $validated = memetik_chat_validate_endpoint($endpoint);
    if (is_wp_error($validated)) {
        return $validated;
    }

    return $validated . '/' . ltrim($path, '/');
}

function memetik_chat_text_length($text)
{
    return function_exists('mb_strlen') ? mb_strlen($text, 'UTF-8') : strlen($text);
}

function memetik_chat_service_request($method, $path, $body = null)
{
    $url = memetik_chat_service_url($path);
    $api_key = get_option(MEMETIK_CHAT_OPTION_API_KEY, '');

    if (is_wp_error($url)) {
        return $url;
    }
    if (!$api_key) {
        return new WP_Error('memetik_missing_api_key', __('Der API-Key ist nicht konfiguriert.', 'memetik-chat'));
    }

    $args = array(
        'method' => $method,
        'timeout' => $method === 'POST' ? 180 : 15,
        'redirection' => 0,
        'headers' => array(
            'X-API-Key' => $api_key,
            'Accept' => 'application/json',
        ),
    );
    if ($body !== null) {
        $args['headers']['Content-Type'] = 'application/json';
        $args['body'] = wp_json_encode($body);
    }

    return wp_safe_remote_request($url, $args);
}

function memetik_chat_test_endpoint()
{
    check_ajax_referer('memetik_chat_test_endpoint', 'nonce');
    if (!current_user_can('manage_options')) {
        wp_send_json_error(array('message' => __('Keine Berechtigung.', 'memetik-chat')), 403);
    }

    $response = memetik_chat_service_request('GET', 'health');
    if (is_wp_error($response)) {
        wp_send_json_error(array('message' => $response->get_error_message()), 502);
    }

    $body = json_decode(wp_remote_retrieve_body($response), true);
    if (wp_remote_retrieve_response_code($response) !== 200 || !is_array($body) || ($body['status'] ?? '') !== 'ok') {
        wp_send_json_error(array('message' => __('Der Dienst hat keine erfolgreiche Health-Antwort geliefert.', 'memetik-chat')), 502);
    }

    wp_send_json_success(array('message' => __('Verbindung erfolgreich.', 'memetik-chat')));
}

function memetik_chat_enqueue_assets()
{
    if (!is_singular() || !has_shortcode(get_post()->post_content ?? '', 'memetik')) {
        return;
    }

    wp_enqueue_style('memetik-chat', plugins_url('assets/chat.css', __FILE__), array(), MEMETIK_CHAT_VERSION);
    wp_enqueue_script('memetik-chat', plugins_url('assets/chat.js', __FILE__), array(), MEMETIK_CHAT_VERSION, true);
    wp_add_inline_script(
        'memetik-chat',
        'window.MemetikChat = ' . wp_json_encode(array(
            'ajaxUrl' => admin_url('admin-ajax.php'),
            'nonce' => wp_create_nonce('memetik_chat_send'),
            'labels' => array(
                'sending' => __('Ada schreibt …', 'memetik-chat'),
                'error' => __('Die Nachricht konnte nicht gesendet werden. Bitte versuche es später erneut.', 'memetik-chat'),
            ),
        )) . ';',
        'before'
    );
}

function memetik_chat_shortcode()
{
    static $instance = 0;
    $instance++;
    $textarea_id = 'memetik-chat-message-' . $instance;

    ob_start();
    ?>
    <section class="memetik-chat" aria-label="<?php esc_attr_e('Chat mit Ada', 'memetik-chat'); ?>">
        <div class="memetik-chat__messages" aria-live="polite" aria-relevant="additions"></div>
        <form class="memetik-chat__form">
            <label class="screen-reader-text" for="<?php echo esc_attr($textarea_id); ?>"><?php esc_html_e('Deine Nachricht', 'memetik-chat'); ?></label>
            <textarea id="<?php echo esc_attr($textarea_id); ?>" name="message" rows="3" maxlength="12000" required></textarea>
            <button type="submit"><?php esc_html_e('Senden', 'memetik-chat'); ?></button>
        </form>
        <p class="memetik-chat__status" role="status" aria-live="polite"></p>
    </section>
    <?php
    return ob_get_clean();
}

function memetik_chat_send()
{
    check_ajax_referer('memetik_chat_send', 'nonce');

    $message = isset($_POST['message']) ? sanitize_textarea_field(wp_unslash($_POST['message'])) : '';
    if ($message === '' || memetik_chat_text_length($message) > 12000) {
        wp_send_json_error(array('message' => __('Bitte gib eine Nachricht mit maximal 12.000 Zeichen ein.', 'memetik-chat')), 400);
    }

    $history_json = isset($_POST['history']) ? wp_unslash($_POST['history']) : '[]';
    $history_input = json_decode($history_json, true);
    if (!is_array($history_input) || count($history_input) > 20) {
        wp_send_json_error(array('message' => __('Der Gesprächsverlauf ist ungültig.', 'memetik-chat')), 400);
    }

    $history = array();
    foreach ($history_input as $item) {
        if (
            !is_array($item)
            || !isset($item['role'], $item['content'])
            || !in_array($item['role'], array('user', 'assistant'), true)
            || !is_string($item['content'])
        ) {
            wp_send_json_error(array('message' => __('Der Gesprächsverlauf ist ungültig.', 'memetik-chat')), 400);
        }
        $content = sanitize_textarea_field($item['content']);
        if ($content === '' || memetik_chat_text_length($content) > 12000) {
            wp_send_json_error(array('message' => __('Ein Verlaufseintrag ist ungültig.', 'memetik-chat')), 400);
        }
        $history[] = array('role' => $item['role'], 'content' => $content);
    }

    $response = memetik_chat_service_request('POST', 'chat', array(
        'message' => $message,
        'history' => $history,
        'session_id' => isset($_POST['session_id'])
            ? sanitize_text_field(wp_unslash($_POST['session_id']))
            : null,
    ));
    if (is_wp_error($response)) {
        wp_send_json_error(array('message' => __('Der Chat-Service ist derzeit nicht erreichbar.', 'memetik-chat')), 502);
    }

    $body = json_decode(wp_remote_retrieve_body($response), true);
    if (
        wp_remote_retrieve_response_code($response) !== 200
        || !is_array($body)
        || !isset($body['answer'])
        || !is_string($body['answer'])
        || trim($body['answer']) === ''
    ) {
        wp_send_json_error(array('message' => __('Der Chat-Service hat keine gültige Antwort geliefert.', 'memetik-chat')), 502);
    }

    wp_send_json_success(array('answer' => $body['answer']));
}
