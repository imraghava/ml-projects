<?php
declare(strict_types=1);

// No Composer: the same files run in native PHP, in php-wasm under Node, and in the browser.
foreach (['Market', 'Session', 'Bots', 'Json', 'App'] as $f) {
    require_once __DIR__ . "/$f.php";
}
