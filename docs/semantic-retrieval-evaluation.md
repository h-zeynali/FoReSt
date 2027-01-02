# Offline E5 Small evaluation

Stage 4B compares [the stage 4A lexical baseline](lexical-retrieval-baseline.md) with multilingual E5 Small for Sources and Context Pack. It runs on synthetic data in disposable local databases. Each path uses the same queries and eligible evidence as its lexical control. Sources reads approved previews of explicitly selected files and validates the scan generation and file digest. Context Pack reads only the selected project's saved pack revisions. Each ranked result keeps its original evidence locator.

## Measured results

The Windows 11 VM exposed two logical processors and about 4.9 GiB of RAM. The experiment used one ONNX CPU thread.

| Path | Lexical relevant hits in top three | E5 relevant hits in top three | Unexpected lexical results | Unexpected E5 results |
| --- | ---: | ---: | ---: | ---: |
| Sources | 8/12 | 12/12 | 1 | 24 |
| Context Pack | 7/11 | 11/11 | 8 | 25 |

The four recovered cases in each path are English synonym, Persian paraphrase, Persian to English and English to Persian. Both cross-language cases reached rank one in each path. Both paths qualify for the hybrid experiment. E5 returned CRC 1G in second place for CRC 10G, and the same-name distractor stayed in first place. Counts of unexpected results include all returned positions. These small fixtures expose specific ranking errors and provide no basis for a production precision estimate.

| Mode | CPU model load | First Sources query | Warm Sources median | Warm Context Pack median | Peak working set | Passage misses |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| RAM | 1.76 s | 2.20 s | 15 ms | 17 ms | 1.14 GiB | 21 |
| New disk cache | 2.02 s | 2.58 s | 16 ms | 17 ms | 1.14 GiB | 21 |
| Disk cache in a new process | 3.87 s | 4.39 s | 37 ms | 30 ms | 1.13 GiB | 0 |

In the RAM run the lexical medians were about 11 ms for Sources and 5 ms for Context Pack. Lexical timings include the local API and evidence checks. Semantic timings measure inference and ranking over the already approved passages. Run-to-run load and timing differences on the VM are not a controlled comparison of storage speed. The disk run reopened and reused all 21 passage vectors. Replaying the conditional rule would invoke the model for five Sources questions and six pack questions out of 12 each and would preserve all four recoveries in each path. The permission probes all passed.

## Prepare the optional environment

From the repository root in PowerShell, with [uv and Python installed](quick-capture.md), run the following commands. The first setup needs network access. The production environment and lockfile do not acquire model dependencies.

~~~powershell
$trial = Join-Path $env:LOCALAPPDATA 'FoReSt-E5-evaluation'
$revision = '614241f622f53c4eeff9890bdc4f31cfecc418b3'
$model = Join-Path $trial $revision
New-Item -ItemType Directory -Force $model | Out-Null
$env:UV_PROJECT_ENVIRONMENT = Join-Path $trial 'venv'
uv sync --locked --no-dev
$python = Join-Path $env:UV_PROJECT_ENVIRONMENT 'Scripts/python.exe'
uv pip install --python $python 'onnxruntime==1.23.2' 'tokenizers==0.22.1' 'psutil==7.1.3' 'httpx==0.29.0'
foreach ($file in @('tokenizer.json', 'onnx/model.onnx')) {
    $target = Join-Path $model (Split-Path -Leaf $file)
    if (!(Test-Path -LiteralPath $target)) {
        curl.exe --fail --location --output "$target.part" "https://huggingface.co/intfloat/multilingual-e5-small/resolve/$revision/$file"
        if ($LASTEXITCODE) { throw 'Model download failed' }
        Move-Item -LiteralPath "$target.part" -Destination $target
    }
}
Remove-Item Env:UV_PROJECT_ENVIRONMENT
~~~

The [pinned model files](https://huggingface.co/intfloat/multilingual-e5-small/tree/614241f622f53c4eeff9890bdc4f31cfecc418b3) use the MIT license. The runner verifies both SHA-256 values before loading. It loads the model on the first semantic query, uses CPU execution, prefixes queries and passages according to the model card, and computes cosine similarity from normalized mean-pooled vectors. Each fixture passage is one short labeled line or statement. The experiment rejects passages over 512 tokens rather than silently truncating them.

## Run offline and compare

~~~powershell
$ram = & $python -m evaluation.semantic_baseline --model-dir $model | ConvertFrom-Json
$cache = Join-Path $trial ("synthetic-" + [guid]::NewGuid().ToString() + ".sqlite3")
$disk = & $python -m evaluation.semantic_baseline --model-dir $model --cache disk --cache-file $cache | ConvertFrom-Json
$restart = & $python -m evaluation.semantic_baseline --model-dir $model --cache disk --cache-file $cache | ConvertFrom-Json
$ram.sources.cases | Format-Table id, direction, lexical_top3, selected, recovered
$ram.context_pack.cases | Format-Table id, direction, lexical_top3, selected, recovered
$disk.resources
$restart.resources
$ram.boundary_checks
~~~

The encoder uses only the supplied files. The cache file contains only vectors of synthetic passages in this experiment. A RAM run starts with an empty cache. A new process with the same disk cache should reuse all 21 valid passage vectors. Queries are encoded on demand. A modified file, disabled source and request for a foreign pack must produce no eligible passages. The same fixture inputs should give the same rankings on repeat within a run.

The report counts raw semantic proposals. `similar_in_top3` identifies labeled technical distractors and `unexpected` counts them as errors. A no-answer query can still return misleading results because this experiment supplies no similarity cutoff. `conditional_calls` and `conditional_missed` replay the optional rule from the full reports. This measures the effect of calling the model only after a complete lexical search with zero results. It does not activate the rule in the application. Model load time, first pass query times and warm cache timings are measured separately in the report. Windows reports the process peak working set. Read the cache and memory figures as measurements for the tested machine and fixtures.

The stage 5 gate is per path. A labeled witness in the semantic top three that is absent from the lexical top three qualifies the path for a separate hybrid experiment. False positives still matter when judging whether a ranking method is suitable for the application.
