# find which failing tests have come from puccin v1.0

#import the list of failing tests

with open('failures.txt') as f:
    failing_tests = f.read().splitlines()

# for each failing test
for test in failing_tests:
    #find the test file name in the failure noticiation line
    py_file = test.split(' ')[1]
    py_file = py_file.split(':')[0]
    # make the py_file a full path
    py_file = '/home/paul/tosca-community-contributions/' + py_file

    # find the matching yaml file for the py file
    yaml_file = py_file.replace('_test.py', '.yaml')
    # check if pucinni is mentioned in the yaml file
    with open(yaml_file) as f:
        yaml_content = f.read()
        if 'Puccini' in yaml_content:
            print(yaml_file)