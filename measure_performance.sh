#!/bin/bash

DBCLI="./dbcli"
TEST_NODE="/c/en/cat"

echo "Measuring performance for goals 1-13..."

for i in {1..13}
do
    echo "Goal $i..."
    if [[ "$i" -eq 9 || "$i" -eq 10 || "$i" -eq 11 || "$i" -eq 12 || "$i" -eq 13 ]]; then
        time $DBCLI $i > /dev/null
    else
        time $DBCLI $i $TEST_NODE > /dev/null
    fi

done

echo "measurement complete"