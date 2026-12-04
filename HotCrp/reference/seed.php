<?php
// Load HotCRP's own test database (test/db.json: users, papers, review assignments)
// exactly as its test suite does (TestRunner::reset_db).
require_once("/srv/hotcrp/test/setup.php");
global $Opt;
$Opt["__no_main"] = true;
initialize_conf("/srv/hotcrp/conf/seed-options.php");
unset($Opt["__no_main"]);
initialize_conf();
TestRunner::reset_db();
fwrite(STDOUT, "seeded\n");
