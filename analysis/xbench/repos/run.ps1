param([string]$name, [string]$a1 = "", [string]$a2 = "")
$O = "$SCRATCH/ana_repos"
if ($name.EndsWith(".py")) {
  wsl.exe -d Ubuntu -- bash -c "sed -i 's/\r$//' $O/py.sh; bash $O/py.sh $name $a1 $a2"
} else {
  wsl.exe -d Ubuntu -- bash -c "sed -i 's/\r$//' $O/$name; bash $O/$name $a1 $a2"
}
