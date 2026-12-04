<?php
// Users-only starting state for the rebuild tests: an empty conference with a chair and the
// 22 named users of HotCRP's test data (test/db.json "contacts": name, email, affiliation, roles).
// No papers, conflicts, tags, reviews, decisions or settings beyond the defaults.
// Every later state is created through the API by test set-up steps.
require_once("/srv/hotcrp/src/init.php");
$conf = initialize_conf();
$root = $conf->root_user();
$chair = Contact::make_keyed($conf, ["email" => "chair@_.com", "name" => "Jane Chair"])->store();
$chair->save_roles(Contact::ROLE_ADMIN | Contact::ROLE_CHAIR | Contact::ROLE_PC, $root);
$json = json_decode(file_get_contents("/srv/hotcrp/test/db.json"));
$us = new UserStatus($root);
$us->set_notify(false);
$n = 0;
foreach ($json->contacts as $c) {
    if ($us->save_user($c)) {
        ++$n;
    } else {
        fwrite(STDERR, "failed: {$c->email}\n");
        exit(1);
    }
}
$conf->qe("delete from Settings where name='setupPhase'");
fwrite(STDOUT, "users seeded: chair + $n\n");
