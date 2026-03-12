"""
List here the alphabets A_g, and the edges (as pairs of indices into the list) whose alternating groups we have.
"""
graphs = [
    # check the three cases we didn't solve by hand
    ([[0,1,2], [0,1], [0,1]], [[0,1], [1,2]], "true"),
    ([[0,1], [0,1], [0,1,2]], [[0,1], [1,2]], "true"),
    ([[0,1,2], [0,1], [0,1,2]], [[0,1], [1,2]], "true"),
    # check some binary alphabet cases
    ([[0,1], [0,1], [0,1]], [[0,1], [1,2]], "false"),
    ([[0,1], [0,1], [0,1], [0,1]], [[0,1], [1,2], [2,3]], "false"),
    # check some singleton alphabets
    ([[0,1,2], [0], [0,1,2]], [[0,1], [1,2]], "false"),
    ([[0,1,2], [0,1,2], [0]], [[0,1], [1,2]], "true"),
    # check a disconnected graph
    ([[0,1,2], [0,1,2], [0,1,2], [0,1,2]], [[0,1], [2,3]], "false"),
    ]

"""
If you are on a system other than Windows, you should be able to
install gappy and modifying this code to call GAP is left as an exercise
for the reader.

On Windows, I do not know how to get easy-to-use GAP bindings,
but we can run GAP through subprocess. I describe how this can be done
with GAP v4.12.2.

In the folder containing run-gap.sh, make run-gap-cli.sh with this content:
    #!/usr/bin/env bash
    cd "$(cygpath --mydocs)"
    /opt/gap-v4.12.2/gap "$@"
It's the same content as before, but it now passes along command line arguments.

In the folder containing gap.bat, make gap-cli.bat with this content:
    @echo off
    setlocal enableextensions
    set TERM=
    cd /d "%~dp0\runtime\bin"
    .\bash --login /run-gap-cli.sh %*
It's the same content as before, but it now passes along command line arguments.

Then replace GAP_CMD below with the path to your gap-cli.bat file. Mine
is shown in the comment.
"""
GAP_CMD = None # r"C:\Program Files\GAP-v4.12.2\gap-cli.bat"

def apply(pi, v):
    for pp in pi[0]:
        v = apply_single((pp, pi[1]), v)
    return v

def apply_single(pi, v):
    for k, u in enumerate(pi[0]):
        for j, s in enumerate(u):
            if v[pi[1][j]] != s:
                break
        else:
            newu = pi[0][(k+1)%len(pi[0])]
            ret = list(v)
            for j, s in enumerate(newu):
                ret[pi[1][j]] = s
            return tuple(ret)
    return v

def applys(l, v):
    ret = v
    for i in reversed(l):
        ret = apply(i, ret)
    return ret

def words(alphabets):
    if alphabets == []:
        yield ()
        return
    for a in alphabets[0]:
        for w in words(alphabets[1:]):
            yield (a,) + w

def get_generators(alphabets, edges):
    permus = []
    for e in edges:
        pairs = []
        a = alphabets[e[0]]
        b = alphabets[e[1]]
        for x in a:
            for y in b:
                pairs.append((x, y))
        oddity = 1 - len(pairs) % 2 # if even, the rotation is one shorter to be even as well
        bigrot = pairs[oddity:len(pairs)]
        permus.append(([bigrot], e))
        smallrot = pairs[:3]
        permus.append(([smallrot], e))
    return permus

def run_gap(gap_body, gap_cmd=GAP_CMD, timeout=15):
    import tempfile
    from pathlib import Path
    import time
    import subprocess
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        script_file = td / "job.g"
        out_file = td / "result.txt"
        log_file = td / "gap_log.txt"

        out_path = str(out_file).replace("\\", "/")
        log_path = str(log_file).replace("\\", "/")

        script = f'''
PrintTo("{log_path}", "script started\\n");
OUTFILE := "{out_path}";;
{gap_body}
AppendTo("{log_path}", "script finished\\n");
QUIT;
'''
        script_file.write_text(script, encoding="utf-8")

        proc = subprocess.Popen(
            ["cmd", "/c", gap_cmd, str(script_file)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )

        deadline = time.time() + timeout
        while time.time() < deadline:
            if out_file.exists():
                stdout, stderr = proc.communicate(timeout=1)
                return out_file.read_text(encoding="utf-8"), log_file.read_text(encoding="utf-8"), stdout, stderr
            time.sleep(0.2)

        try:
            stdout, stderr = proc.communicate(timeout=1)
        except Exception:
            proc.kill()
            stdout, stderr = proc.communicate()

        log_text = log_file.read_text(encoding="utf-8") if log_file.exists() else "<no log file>"
        raise RuntimeError(
            "GAP timed out.\n\n"
            f"Log:\n{log_text}\n\n"
            f"Stdout bytes:\n{stdout!r}\n\n"
            f"Stderr bytes:\n{stderr!r}"
        )

def gap_eval(gap_body, gap_cmd=GAP_CMD):
    result, log, stdout, stderr = run_gap(r'''
PrintTo(OUTFILE, String(%s), "\n");
''' % gap_body, gap_cmd)
    return result.rstrip()

def get_gap_code(graph):
    alphabets, edges = graph
    permus = get_generators(alphabets, edges)
    w2n = {}
    n2w = {}
    running = 1
    for I in words(alphabets):
        n2w[running] = I
        w2n[I] = running
        running += 1
    dicts = [{} for p in permus]
    for I in w2n:
        for i, p in enumerate(permus):
            J = apply(p, I)
            dicts[i][w2n[I]] = w2n[J]
    ss = []
    for j in range(len(permus)):
        s = "AsPermutation(PartialPerm([" + ", ".join(map(str, n2w)) + "], [" + ", ".join(map(str, [dicts[j][i] for i in n2w])) + "]))"
        ss.append(s)
    code = "IsNaturalAlternatingGroup(Group(" + ", ".join(ss) + "))"
    return code

if not GAP_CMD:
    print("Path to GAP executable not provided.")
    print("Please copy and paste the following code snippets in GAP.")
for graph in graphs:
    alphabets, edges, expected = graph
    code = get_gap_code((alphabets, edges))
    if GAP_CMD:
        result = gap_eval(code)
        print("Result was", result, "and expected", expected)
    else:
        print("Check that this evaluates to %s:" % expected)
        print(code + ";")
        print()

