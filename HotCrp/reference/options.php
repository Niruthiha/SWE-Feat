<?php
// Web-server options: HotCRP's own test configuration (test/options.php), adapted to Docker.
global $Opt;
include("/srv/hotcrp/test/options.php");
$Opt["dbHost"] = "db";
$Opt["contactdbDsn"] = null;            // no cross-conference contact database
unset($Opt["hooks"]["send_mail"]);      // the mail-capturing hook exists only in the test harness
$Opt["include"] = [];
$Opt["paperSite"] = getenv("HOTCRP_SITE") ?: "http://localhost:8080/";
$Opt["sendEmail"] = false;
