# a bash script to run tests test of defns_2_caps.py


set -e
printf "Running defns_2_caps.py test...\n"
python defns_2_caps.py 'input.yaml' -o 'new.yaml'
