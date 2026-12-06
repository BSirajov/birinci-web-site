<?php
namespace Birinci\Feedback;

// This transport is embedded in staging's five feedback handlers. The password
// lives beside public_html, never in the public runtime or deployment archive.
function staging_smtp_send($to, $subject, $body, $headers) {
    $passwordFile = dirname(__DIR__, 2) . '/private-feedback/smtp-password.txt';
    $raw = @file_get_contents($passwordFile, false, null, 0, 4097);
    if (!is_string($raw) || strlen($raw) > 4096) {
        error_log('Birinci staging SMTP: private password file missing or unreadable');
        return false;
    }
    // Remove an editor-added final newline; preserve spaces in the password.
    $password = rtrim($raw, "\r\n");
    if ($password === '' || preg_match('/[\r\n\x00]/', $password)) {
        error_log('Birinci staging SMTP: invalid private password file');
        return false;
    }
    if (!function_exists('curl_init') ||
        !in_array('smtps', curl_version()['protocols'] ?? [], true)) {
        error_log('Birinci staging SMTP: PHP cURL SMTPS support is required');
        return false;
    }
    // Fixed endpoints and addresses: request fields cannot select the SMTP
    // server, authentication identity, envelope sender or recipient.
    if ($to !== 'info@birinci.cloud' || preg_match('/[\r\n]/', $subject)) {
        return false;
    }
    $wireHeaders = [
        'Date: ' . gmdate('D, d M Y H:i:s') . ' +0000',
        'Message-ID: <' . bin2hex(random_bytes(16)) . '@birinci.cloud>',
        'To: <info@birinci.cloud>',
        'Subject: ' . $subject,
        $headers,
    ];
    $wire = implode("\r\n", $wireHeaders) . "\r\n\r\n" . $body;
    $wire = preg_replace('/\r\n|\r|\n/', "\r\n", $wire);
    $wire = rtrim($wire, "\r\n") . "\r\n";
    $input = fopen('php://temp', 'w+b');
    if (!$input) return false;
    if (fwrite($input, $wire) !== strlen($wire)) {
        fclose($input);
        return false;
    }
    rewind($input);
    $ch = curl_init('smtps://smtp.hostinger.com:465');
    if ($ch === false) {
        fclose($input);
        return false;
    }
    try {
        $configured = curl_setopt_array($ch, [
            CURLOPT_PROTOCOLS => CURLPROTO_SMTPS,
            CURLOPT_USERNAME => 'info@birinci.cloud',
            CURLOPT_PASSWORD => $password,
            CURLOPT_MAIL_FROM => '<info@birinci.cloud>',
            CURLOPT_MAIL_RCPT => ['<info@birinci.cloud>'],
            CURLOPT_UPLOAD => true,
            CURLOPT_INFILE => $input,
            CURLOPT_INFILESIZE => strlen($wire),
            CURLOPT_SSL_VERIFYPEER => true,
            CURLOPT_SSL_VERIFYHOST => 2,
            CURLOPT_SSLVERSION => CURL_SSLVERSION_TLSv1_2,
            CURLOPT_CONNECTTIMEOUT => 10,
            CURLOPT_TIMEOUT => 30,
            CURLOPT_FOLLOWLOCATION => false,
            CURLOPT_RETURNTRANSFER => true,
        ]);
        $result = $configured ? curl_exec($ch) : false;
        $code = (int) curl_getinfo($ch, CURLINFO_RESPONSE_CODE);
        $ok = $result !== false && $code === 250;
        if (!$ok) {
            // Numeric diagnostics only: never log passwords or message content.
            error_log('Birinci staging SMTP: curl=' . curl_errno($ch) . '; smtp=' . $code);
        }
        return $ok;
    } catch (\Throwable $error) {
        error_log('Birinci staging SMTP: transport failed');
        return false;
    } finally {
        curl_close($ch);
        fclose($input);
    }
}
