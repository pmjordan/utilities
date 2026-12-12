ubi=$(grep -r -i -l ubicity tests/tosca_2_0/*)
# printf "The following test modules contain ubicity tests:\n%s\n" "$ubi"
log_file="testreport.txt"
cat /dev/null > "$log_file" # Clear the log file before appending new results
for module in $ubi; do
    test_file="${module%.*}_test.py"
    # printf "Checking if test file %s exists...\n" "$test_file"
    if [ -f "$test_file" ]; then
        pytest $test_file | tee -a $log_file
    else
        printf "Test file %s does not exist. Skipping.\n" "$test_file"  
    fi

done

    
