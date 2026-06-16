# MongoDB CSKG Knowledge Graph Explorer

```text
Course Project: Databases 2
Dataset: Common Sense Knowledge Graph (CSKG)
Database: MongoDB
Interface: Python command-line tool
```

This project builds a MongoDB-backed command-line tool for importing, storing, querying, and analyzing the Common Sense Knowledge Graph. The system loads a large TSV graph dataset into MongoDB, represents concepts as nodes and relationships as edges.

The focus of the project is not only storing the data, but also making large graph queries practical through indexing, precomputed statistics, and efficient traversal algorithms.

## Quick Facts

| Item | Value |
| --- | --- |
| Dataset file | `cskg.tsv` |
| Dataset size | 6,001,531 graph edges |
| Imported nodes | 2,160,968 |
| Database | MongoDB |
| Database name | `cskg_db` |
| Main CLI | `dbcli.py` |
| Import script | `import_data.py` |
| Performance script | `measure_performance.sh` |
| Main language | Python 3 |

## Table of Contents

1. [Project Purpose](#project-purpose)
2. [System Architecture](#system-architecture)
3. [Project Files](#project-files)
4. [Dataset Structure](#dataset-structure)
5. [MongoDB Data Model](#mongodb-data-model)
6. [Setup and Running](#setup-and-running)
7. [Command Reference](#command-reference)
8. [How the Queries Work](#how-the-queries-work)
9. [Results](#results)
10. [Example Demonstration](#example-demonstration)
11. [Timing and Performance](#timing-and-performance)
12. [Error Handling](#error-handling)
13. [Implementation Highlights](#implementation-highlights)
14. [Limitations and Future Work](#limitations-and-future-work)
15. [Self-Evaluation Placeholder](#self-evaluation-placeholder)

## Project Purpose

The project answers a practical database question:

> How can a large knowledge graph be imported into MongoDB and queried efficiently from a command-line tool?

To answer that, the project:

- reads the CSKG TSV dataset,
- converts graph records into MongoDB documents,
- stores unique nodes separately from edges,
- builds indexes for common graph lookups,
- precomputes expensive neighbor statistics,
- records example outputs and performance timings.

## System Architecture

```text
                 cskg.tsv
                    |
                    v
             import_data.py
                    |
                    v
        +-------------------------+
        |       MongoDB           |
        |       cskg_db           |
        +-------------------------+
        | nodes                   |
        | edges                   |
        | neighbor_counts         |
        +-------------------------+
                    |
                    v
               dbcli.py
```

The import script prepares the database. The CLI script uses that database to answer graph questions.

## Project Files

| File or Folder | Role in the Project |
| --- | --- |
| `cskg.tsv` | Main CSKG dataset in tab-separated format. |
| `import_data.py` | Imports the dataset into MongoDB and creates indexes. |
| `dbcli.py` | Main command-line interface for goals 1-18. |
| `dbcli` | Executable wrapper for running the CLI more easily. |
| `measure_performance.sh` | Runs timing tests for the implemented commands. |
| `test_results/` | Contains saved outputs and measured timings. |
| `Databases 2, Projects 2026 - projects2026.pdf` | Assignment description. |
| `Databases 2, Projects 2026, class 2 - projects2026_tool_spec (1).pdf` | Tool specification. |

## Dataset Structure

The input dataset is `cskg.tsv`. It is a tab-separated file where each row represents one directed relationship between two graph nodes.

The important columns are:

| Column | Meaning |
| --- | --- |
| `id` | Unique edge identifier. |
| `node1` | Source node id. |
| `relation` | Relationship type. |
| `node2` | Target node id. |
| `node1;label` | Human-readable label for `node1`. |
| `node2;label` | Human-readable label for `node2`. |
| `relation;label` | Human-readable relation name. |
| `source` | Original source of the knowledge statement. |
| `sentence` | Evidence sentence or text. |

Example row structure:

```text
node1 -> relation -> node2
```

In graph terms:

- `node1` becomes the source.
- `node2` becomes the target.
- `relation` becomes the edge label.
- labels are stored so results are readable during demos.

## MongoDB Data Model

The MongoDB database is named:

```text
cskg_db
```

It contains three main collections.

### Collection 1: `nodes`

The `nodes` collection stores one document for each unique graph node.

```json
{
  "_id": "/c/en/cat",
  "l": "cat",
  "in_degree": 10,
  "out_degree": 20,
  "degree": 30
}
```

| Field | Description |
| --- | --- |
| `_id` | Unique CSKG node id. |
| `l` | Best readable label found for the node. |
| `in_degree` | Number of incoming edges. |
| `out_degree` | Number of outgoing edges. |
| `degree` | Total incoming plus outgoing edges. |

### Collection 2: `edges`

The `edges` collection stores the graph relationships.

```json
{
  "s": "/c/en/cat",
  "t": "/c/en/animal",
  "r": "/r/IsA",
  "sent": "[[cat]] is an [[animal]]."
}
```

| Field | Description |
| --- | --- |
| `s` | Source node id. |
| `t` | Target node id. |
| `r` | Relation id. |
| `sent` | Supporting sentence. |

### Collection 3: `neighbor_counts`

The `neighbor_counts` collection stores precomputed unique neighbor totals. This makes global queries faster, especially the commands that need to find nodes with the highest or lowest number of unique neighbors.

## Indexing Strategy

The project creates indexes on the fields most often used in graph lookups:

| Index | Why It Helps |
| --- | --- |
| `edges.s` | Fast outgoing-edge queries. |
| `edges.t` | Fast incoming-edge queries. |
| `edges.s, edges.r` | Fast outgoing relation-based matching. |
| `edges.t, edges.r` | Fast incoming relation-based matching. |
| `edges.r, edges.t` | Fast similar-node searches. |
| `nodes.degree` | Faster degree-based operations. |
| `nodes.in_degree` | Faster incoming-degree checks. |
| `nodes.out_degree` | Faster outgoing-degree checks. |
| `neighbor_counts.count` | Faster global neighbor statistics. |

Without these indexes, many commands would need to scan millions of edge documents.

## Setup and Running

### 1. Start MongoDB

MongoDB must be available locally at:

```text
mongodb://localhost:27017/
```

### 2. Install PyMongo

```bash
pip install pymongo
```

### 3. Import the Dataset

```bash
./dbcli.py init cskg.tsv
```

Alternative:

```bash
python3 import_data.py cskg.tsv
```

During import, the script:

1. clears old project collections,
2. creates MongoDB indexes,
3. reads the TSV file,
4. inserts edges in batches of 50,000,
5. builds the unique node collection,
6. calculates unique neighbor counts.

### 4. Run the CLI

```bash
./dbcli.py 1 /c/en/polytope
```

The wrapper can also be used:

```bash
./dbcli 1 /c/en/polytope
```

## Command Reference

| Goal | Command | Description |
| --- | --- | --- |
| 1 | `./dbcli.py 1 <node_id>` | List direct successors. |
| 2 | `./dbcli.py 2 <node_id>` | Count direct successors. |
| 3 | `./dbcli.py 3 <node_id>` | List direct predecessors. |
| 4 | `./dbcli.py 4 <node_id>` | Count direct predecessors. |
| 5 | `./dbcli.py 5 <node_id>` | List all unique neighbors. |
| 6 | `./dbcli.py 6 <node_id>` | Count all unique neighbors. |
| 7 | `./dbcli.py 7 <node_id>` | List two-hop successors. |
| 8 | `./dbcli.py 8 <node_id>` | List two-hop predecessors. |
| 9 | `./dbcli.py 9` | Count all nodes. |
| 10 | `./dbcli.py 10` | Count nodes with no outgoing edges. |
| 11 | `./dbcli.py 11` | Count nodes with no incoming edges. |
| 12 | `./dbcli.py 12` | Find node or nodes with the most unique neighbors. |
| 13 | `./dbcli.py 13` | Count nodes with exactly one unique neighbor. |
| 14 | `./dbcli.py 14 <old_id> <new_id> <new_label>` | Rename a node id and label. |
| 15 | `./dbcli.py 15 <node_id>` | Find similar nodes by shared graph patterns. |
| 16 | `./dbcli.py 16 <node1_id> <node2_id>` | Find a shortest undirected path. |
| 17 | `./dbcli.py 17 <node_id> <distance>` | Find synonym-related nodes at a distance. |
| 18 | `./dbcli.py 18 <node_id> <distance>` | Find antonym-related nodes at a distance. |

## How the Queries Work

### Goals 1-4: Directional Neighbors

These commands use the graph direction.
how:

1-2

Find all edges where this node is the source.
Then return the target nodes.

3-4

Find all edges where this node is the target.
Then return the source nodes.
```text
source node --relation--> target node
```

- successors are outgoing targets,
- predecessors are incoming sources.

### Goals 5-6: Undirected Neighbors

These commands ignore edge direction and combine:
It collects all nodes directly connected to node_id via any relation, whether incoming or outgoing, and returns them as a deduplicated se
- outgoing targets,
- incoming sources.

Basicly the program combines incoming outgoing connections and then removes the duplicates using python sets

### Goals 7-8: Two-Hop Search
given node A, it returns all nodes reachable by traversing exactly two edges from A
It takes a db (database connection) and a node_id as input.
It first finds the direct successors (children) of node_id using distinct_targets(db, node_id).
For each of those direct successors, it finds their direct successors (the "grandchildren" of the original node).
All results are collected into a set, so duplicates are automatically removed.

Goal 7 finds:

```text
node -> successor -> successor
```

Goal 8 finds:

Find direct predecessors – It calls distinct_sources(db, node_id) to get all immediate parents (first-hop predecessors) of node_id.
Go one level deeper – For each of those direct parents, it calls distinct_sources(db, parent) again to find their parents — the grandparents of the original node.
Collect and deduplicate – All grandparent-level nodes are added to a set, so duplicates are automatically removed.
Return the result – A set of all unique two-hop predecessors
```text
predecessor -> predecessor -> node
```

Basicaly For two-hop search, the program follows two graph steps.

### Goals 9-13: Graph-Wide Statistics
9:This counts all nodes.

10:This counts nodes with no outgoing edges.

11:This counts nodes with no incoming edges.
These commands use stored degree information and the `neighbor_counts` collection. This avoids recomputing expensive statistics every time a command is run.

### Goal 14: Rename Node

The rename command updates both the node collection and all edge references.

If the id changes, the command:

1. inserts the renamed node,
2. deletes the old node id,
3. updates edges where the node is a source,
4. updates edges where the node is a target.

### Goal 15: Similar Nodes

This command searches for nodes that share graph patterns with the input node.

It compares:

- outgoing edges with the same relation and target,
- incoming edges with the same source and relation.

This gives a graph-based idea of similarity.

### Goal 16: Shortest Path

The shortest path command uses bidirectional breadth-first search.
Instead of searching only from the start node, it searches from both ends:

```text
start node --->     <--- target node
```

When the two searches meet, the path is reconstructed and printed in order.

### Goals 17-18: Synonym and Antonym Distance

These commands only use:

- `/r/Synonym`
- `/r/Antonym`

We use Relation logic as 
The algorithm tracks whether the path contains an even or odd number of antonym edges.

| Antonym Edge Count | Meaning |
| --- | --- |
| Even | synonym-like result |
| Odd | antonym-like result |

## Results

The following results were measured from the imported MongoDB database.

| Metric | Result |
| --- | ---: |
| Total graph edges | 6,001,531 |
| Total imported nodes | 2,160,968 |
| Nodes with no outgoing edges | 649,184 |
| Nodes with no incoming edges | 1,129,781 |
| Nodes with exactly one unique neighbor | 1,276,217 |

The node with the most unique neighbors is:

```text
slang /c/en/slang
```

## Example Demonstration

### Example 1: Direct Successors

```bash
./dbcli 1 /c/en/polytope
```

```text
poly     /c/en/poly
polytope /c/en/polytope
tope     /c/en/tope
```

### Example 2: Count Successors

```bash
./dbcli 2 /c/en/army
```

```text
181
```

### Example 3: Count Unique Neighbors

```bash
./dbcli 6 /c/en/tower
```

```text
254
```

### Example 4: Shortest Path

```bash
./dbcli 16 /c/en/tree /c/en/cryptonymic
```

```text
tree        /c/en/tree
leaf        /c/en/leaf
rhubarb     /c/en/rhubarb/n/wikt/en_1
code name   /c/en/code_name
cryptonymy  /c/en/cryptonymy/n
cryptonym   /c/en/cryptonym
cryptonymic /c/en/cryptonymic
```

### Example 5: Synonym Distance

```bash
./dbcli 17 /c/en/out_with_it 5
```

```text
conciseness         /c/en/conciseness
cut to quick        /c/en/cut_to_quick/v
directness          /c/en/directness
plod                /c/en/plod
straightforwardness /c/en/straightforwardness
talk turkey         /c/en/talk_turkey/v
terseness           /c/en/terseness
```

## Timing and Performance

Timing data is stored in `test_results/prof_times.tsv`.

| Goal | Time | Output Lines | Command |
| --- | ---: | ---: | --- |
| 1 | 0.71 s | 3 | `./dbcli 1 /c/en/polytope` |
| 2 | 0.71 s | 1 | `./dbcli 2 /c/en/army` |
| 3 | 0.71 s | 4 | `./dbcli 3 Q618164` |
| 4 | 0.70 s | 1 | `./dbcli 4 /c/en/root` |
| 5 | 0.71 s | 4 | `./dbcli 5 /c/en/sand_cat` |
| 6 | 0.70 s | 1 | `./dbcli 6 /c/en/tower` |
| 7 | 0.70 s | 7 | `./dbcli 7 /c/en/coco` |
| 8 | 0.71 s | 5 | `./dbcli 8 fn:fe:deceiver` |
| 9 | 0.72 s | 1 | `./dbcli 9` |
| 10 | 0.72 s | 1 | `./dbcli 10` |
| 11 | 0.71 s | 1 | `./dbcli 11` |
| 12 | 0.74 s | 1 | `./dbcli 12` |
| 13 | 0.71 s | 1 | `./dbcli 13` |
| 14 | 0.70 s | 1 | `./dbcli 14 /c/en/allocator asdf asdf` |
| 15 | 0.72 s | 8 | `./dbcli 15 /c/en/crystallised` |
| 16 | 0.70 s | 7 | `./dbcli 16 /c/en/tree /c/en/cryptonymic` |
| 17 | 0.70 s | 7 | `./dbcli 17 /c/en/out_with_it 5` |
| 18 | 0.71 s | 8 | `./dbcli 18 /c/en/pendulum 2` |

### Performance Summary

Most tested commands complete in about:

```text
0.70-0.74 seconds
```

This performance is mainly due to:

- indexed lookups on source and target node fields,
- compound indexes for relation-based searches,
- batch insertion during import,
- precomputed neighbor counts for global statistics.

## Error Handling

The CLI validates common failure cases before running queries.

| Error Case | Program Response |
| --- | --- |
| Missing arguments | Prints expected command format. |
| Unknown goal number | Prints that the task does not exist. |
| Database not initialized | Prints that the database is not initialized. |
| Node id does not exist | Prints the missing id. |
| Invalid distance | Prints the correct goal format. |
| Rename target already exists | Prevents overwriting another node. |

## Implementation Highlights

### Efficient Import

The import script inserts edges in batches of 50,000. This reduces overhead compared with inserting each edge separately.

### Readable Output

The program prints both labels and node ids:

```text
label    node_id
```

This is important because CSKG ids can be hard to understand without labels.

### Precomputed Statistics

The project calculates `neighbor_counts` once during import. This makes repeated global statistics queries much faster.

### Bidirectional Shortest Path

The shortest path command searches from both the start and target nodes. This reduces the search space on a large graph.

### Relation Parity for Antonyms

The synonym and antonym commands track how many antonym edges are crossed. This gives more meaningful results than simply following synonym and antonym edges without logic.

## Limitations and Future Work

| Limitation | Possible Improvement |
| --- | --- |
| Importing the full dataset can take time. | Add progress logging with estimated remaining time. |
| Very highly connected nodes may still be expensive. | Add query limits or pagination. |
| Goal 14 modifies the database permanently. | Add a confirmation mode or dry-run option. |
| Shortest path output only prints nodes. | Include relation names between path steps. |
| The interface is command-line only. | Add a small web dashboard for demos. |
| Timing file does not include every goal. | Extend the benchmark script to cover all goals consistently. |

## Final Summary

Our project successfully imports a large knowledge graph into MongoDB and provides a working command-line interface for graph exploration. The design separates nodes from edges, uses indexes to improve query speed, and precomputes neighbor statistics for expensive graph-wide operations. The result is a functional database tool that can answer the required project goals and produce readable outputs suitable for demonstration.

## Self-Evaluation

The project works, but there are still some limitations.

First, importing the full dataset can take time because the dataset is very large.

Second, very highly connected nodes may still be expensive to query.

Third, the command-line interface is useful, but not very visual.

Fourth, the shortest path output currently prints only nodes. It could be improved by also showing relation names between the nodes.

In the future, I would improve the project by adding:

progress logging during import,
pagination for very large results,
a dry-run mode for the rename command,
relation names in shortest path output,
and possibly a small web dashboard for easier demonstrations.
