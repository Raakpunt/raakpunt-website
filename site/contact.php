<?php
/*
 * Contactformulier raakpunt.com
 * Ontvangt het formulier van de homepage en mailt het naar Daan. Er wordt niets op de server bewaard,
 * behalve een korte, gehashte teller per bezoeker tegen misbruik (na een uur weg).
 */

declare(strict_types=1);

const ONTVANGER   = 'daan@raakpunt.com';
const AFZENDER    = 'daan@raakpunt.com';   // bestaand adres op het eigen domein, zodat de mail niet als spam landt
const MAX_PER_UUR = 5;
const MIN_SECONDEN = 3;                     // sneller invullen dan dit is vrijwel altijd een robot

header('Content-Type: application/json; charset=utf-8');
header('X-Content-Type-Options: nosniff');
header('Cache-Control: no-store');

function antwoord(int $status, bool $ok, string $melding = ''): void
{
    http_response_code($status);
    echo json_encode(['ok' => $ok, 'melding' => $melding], JSON_UNESCAPED_UNICODE);
    exit;
}

function veld(string $naam, int $max): string
{
    $waarde = isset($_POST[$naam]) && is_string($_POST[$naam]) ? trim($_POST[$naam]) : '';
    if (mb_strlen($waarde, 'UTF-8') > $max) {
        antwoord(400, false, 'Een van de velden is te lang.');
    }
    return $waarde;
}

function regel(string $tekst): string
{
    // Geen regeleinden in waarden die in de kop van de mail komen.
    return trim(preg_replace('/[\r\n\t]+/', ' ', $tekst) ?? '');
}

if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'POST') {
    header('Allow: POST');
    antwoord(405, false, 'Alleen versturen via het formulier.');
}

// Robots: een verborgen veld dat mensen leeg laten, en een minimale invultijd.
if (veld('website', 200) !== '') {
    antwoord(200, true);   // doe alsof het gelukt is, zodat een robot niet gaat proberen
}
$start = (int) veld('t', 20);
if ($start > 0 && (time() - intdiv($start, 1000)) < MIN_SECONDEN) {
    antwoord(400, false, 'Dat ging wel erg snel. Probeer het over een paar seconden opnieuw.');
}

$voornaam    = regel(veld('voornaam', 80));
$achternaam  = regel(veld('achternaam', 120));
$email       = regel(veld('email', 200));
$organisatie = regel(veld('organisatie', 200));
$dienst      = regel(veld('dienst', 100));
$bericht     = veld('bericht', 5000);

if ($voornaam === '' || $achternaam === '' || $email === '' || $bericht === '') {
    antwoord(400, false, 'Vul je naam, e-mailadres en bericht in.');
}
if (!filter_var($email, FILTER_VALIDATE_EMAIL)) {
    antwoord(400, false, 'Dit e-mailadres lijkt niet te kloppen.');
}

// Teller per bezoeker, alleen als hash van het IP-adres, een uur bewaard.
$map = sys_get_temp_dir() . '/raakpunt-contact';
if (!is_dir($map)) {
    @mkdir($map, 0700, true);
}
$sleutel = $map . '/' . hash('sha256', ($_SERVER['REMOTE_ADDR'] ?? '') . '|raakpunt');
$nu = time();
$momenten = [];
if (is_file($sleutel)) {
    $momenten = array_filter(
        array_map('intval', explode(',', (string) @file_get_contents($sleutel))),
        static fn (int $m): bool => $m > $nu - 3600
    );
}
if (count($momenten) >= MAX_PER_UUR) {
    antwoord(429, false, 'Je hebt al een paar berichten gestuurd. Probeer het later opnieuw, of mail direct.');
}

$onderwerp = 'Contactformulier website' . ($dienst !== '' ? ' (' . $dienst . ')' : '');
$tekst = "Naam: {$voornaam} {$achternaam}\n"
       . "E-mail: {$email}\n"
       . ($organisatie !== '' ? "Organisatie: {$organisatie}\n" : '')
       . ($dienst !== '' ? "Interesse: {$dienst}\n" : '')
       . "\n" . str_replace(["\r\n", "\r"], "\n", $bericht) . "\n";

$koppen = implode("\r\n", [
    'From: Website Raakpunt <' . AFZENDER . '>',
    'Reply-To: ' . $email,
    'MIME-Version: 1.0',
    'Content-Type: text/plain; charset=UTF-8',
    'Content-Transfer-Encoding: 8bit',
    'X-Mailer: raakpunt.com',
]);

$verstuurd = mail(
    ONTVANGER,
    mb_encode_mimeheader($onderwerp, 'UTF-8', 'B'),
    $tekst,
    $koppen,
    '-f' . AFZENDER
);

if (!$verstuurd) {
    antwoord(502, false, 'Versturen lukte niet.');
}

$momenten[] = $nu;
@file_put_contents($sleutel, implode(',', $momenten), LOCK_EX);

antwoord(200, true, 'Je bericht is verstuurd. Ik reageer binnen één werkdag.');
