#!/usr/bin/env python3
import subprocess
import os
import shutil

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

# for each file in the list copy it to a temporary directory preserving its path
tempdir = '/home/paul/tosca-community-contributions/tests/tosca_2_0_temp/'
# remove the tempdir if it exists
if os.path.exists(tempdir):
    shutil.rmtree(tempdir)
os.makedirs(tempdir, exist_ok=True)
for file in file_list:
    dest_fpath = os.path.join(tempdir, file)
    os.makedirs(os.path.dirname(dest_fpath), exist_ok=True)
    shutil.copy(os.path.join(gittop, file), os.path.join(tempdir, file))

# use git to revert the files in the list
for file in file_list:
    subprocess.run(f'git checkout -- {file}', shell=True, cwd=gittop)

# now run the convert_case.py script on the files
for file in file_list:
    subprocess.run(f'python3 /home/paul/tosca-community-contributions/convert_case.py "{file}"', shell=True)

# and look for any difference between the newly created file and the orginal one in the temp directory
for file in file_list:
    result = subprocess.run(
        f'diff -u "{os.path.join(tempdir, file)}" "{os.path.join(gittop, file)}"',
        shell=True,
        capture_output=True,
        text=True
    )
    diff_output = result.stdout.strip()
    if diff_output:
        print(f"Changes in {file}:\n{diff_output}\n")