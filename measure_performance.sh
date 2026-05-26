#!/bin/bash

DBCLI="./dbcli.py"
TEST_NODE="/c/en/cat"

echo "Measuring performance for goals 1-18..."

for i in {1..18}
do
    echo "Goal $i..."
    case "$i" in
        9|10|11|12|13)
            time $DBCLI "$i" > /dev/null
            ;;
        14)
            time $DBCLI 14 /c/en/cat /c/en/cat cat > /dev/null
            ;;
        16)
            time $DBCLI 16 /c/en/cat /c/en/hair > /dev/null
            ;;
        17|18)
            time $DBCLI "$i" /c/en/good 1 > /dev/null
            ;;
        *)
            time $DBCLI "$i" "$TEST_NODE" > /dev/null
            ;;
    esac

done

echo "measurement complete"
