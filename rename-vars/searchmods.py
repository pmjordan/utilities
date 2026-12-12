#!/usr/bin/env python3
import subprocess
import os

# Get the base directory of git repository
result = subprocess.run(
    'git rev-parse --show-toplevel',
    shell=True,
    capture_output=True,
    text=True
)
gittop = result.stdout.strip()

# get a list of recently edited YAML files in the tosca_2_0 directory
result = subprocess.run(
	'git status --porcelain |grep ".yaml"|grep "^ M" | cut -d" " -f3-',
	shell=True,
	capture_output=True,
	text=True
)
file_list = result.stdout.strip()
file_list = file_list.splitlines()

pattern = "input"
# for each file in the list search for a pattern in its content
for file in file_list:
    with open(os.path.join(gittop, file), 'r') as f:
        content = f.read()
        if pattern in content:
            print(f"{file}")