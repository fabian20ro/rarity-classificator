# Private Nemotron input preflight

Rebuild from the [coverage archive](../2026-12-18-nemotron-coverage/README.md)
and original queue index. Use the project environment and local llama.cpp
headers and library (tested with build 13368). Set archive to build/d1 and
gguf to the local NVIDIA-Nemotron-3.5-Decision-8B-Q8_0.gguf file.

```sh
dir=docs/research/2026-12-18-nemotron-strict
work=$(mktemp -d)
lib=$(brew --prefix llama.cpp)
c++ -std=c++17 -I"$lib/include" -I"$(brew --prefix ggml)/include" \
  "$dir/count.cpp" "$lib/lib/libllama.dylib" -Wl,-rpath,"$lib/lib" -o "$work/count"
PYTHONPATH=src python "$dir/prepare.py" "$archive" "$work/count" "$gguf" "$work/out"
diff -u "$dir/report.json" "$work/out/report.json"
```

The counter reads only vocabulary metadata. No tensors, inference or server.
Counts refer to sorted UTF-8 JSON. All 692 prior records used 106 more
input tokens than this serialization. Reserve 512 for wrapping changes.
Largest defined payload 2,149 and control 632 before allowance. Check the
runtime context and both batch limits before any future calls.

forms.csv contains all 1,770 pairs and their hashes. **Only first.csv**
is the proposed initial queue (1,768). Never run a directory glob.
Hold iest (pronoun missing) and mula (noun missing). All 1,867 inventory
IDs are retained. The smallest ID supplies the historical inventory type.
Use every LOC POS and the retained senses, including parent definitions.
Both arms use the archived Score question. Only the senses list changes.
Neither arm contains reference scores, baseline predictions or queue flags.

links.csv maps each one-based sense position to its source records and
records every exclusion. The conservative filter rejects 21 noun senses
without explicit gender overlap and 55 senses or chains with exclusively
intransitive tags against VT. This is a screening assumption. Keep mixed
tags and reflexive uses. Prefer the nearest explicit number restriction
over a conflicting inherited number tag. Preserve nonexclusive usage.
The private set contains 4,750 projected senses including both held forms.

Conditional plan only. First request the defined arm. If the native lower
median is 3, request the control. Record a 4 → 3 only for a control of 4.
No authorization to classify, upload or alter scores is implied.
