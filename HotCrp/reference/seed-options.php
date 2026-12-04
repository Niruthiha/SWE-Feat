<?php
// Seeding options: as the web server, plus the test harness's mail hook (used by TestRunner::reset_db).
global $Opt;
include("/srv/hotcrp/conf/options.php");
$Opt["hooks"]["send_mail"] = "MailChecker::send_hook";
