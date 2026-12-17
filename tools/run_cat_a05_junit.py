#!/usr/bin/env python3
"""Run the canonical A05 selection, preserving JUnit Platform's real method IDs.

Gradle's display-name XML cannot identify class#method(). Use the matching
JUnit Platform 1.11.4 console for the pure decision only. The domain/guard
Gradle build and Paper integration checks remain separate.
"""
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

CONSOLE_SHA256 = "b016ef6b1c3454d6d7c2c88ce081dabf289699686af6622d6e4e2e1b54b4a2fc"
DOMAIN = "co/surumene/simplecoins/domain"
SOURCE = Path("Lifecycle/Works/.cat-flow/generated/A05WclEvidenceGeneratedTest.java")


def main(args):
    if len(args) != 2 or not re.fullmatch(r"case\.s[0-7]|all", args[1]):
        sys.exit("usage: run_cat_a05_junit.py REPORT.xml case.s0..case.s7|all")
    report = Path(args[0]).resolve()
    root = Path(__file__).resolve().parents[1]
    console = Path(os.environ["JUNIT_CONSOLE_JAR"]).resolve(strict=True)
    if hashlib.sha256(console.read_bytes()).hexdigest() != CONSOLE_SHA256:
        sys.exit("Unexpected JUnit Platform console digest")
    source = (root / SOURCE).read_text(encoding="utf-8")
    selected = [f"case.s{i}" for i in range(8)] if args[1] == "all" else [args[1]]
    if re.findall(r'@DisplayName\("([^"]+)"\)', source) != selected:
        sys.exit("Generated selection differs from requested A05 cases")
    name, = re.findall(r"^final class (GeneratedA05WclEvidenceCase[0-9a-f]{12}Test) ", source, re.M)
    fqcn = DOMAIN.replace("/", ".") + ".generated." + name
    with tempfile.TemporaryDirectory(prefix="a05-") as tmp:
        subprocess.run(["java", "-m", "jdk.compiler/com.sun.tools.javac.Main",
                        "-proc:none", "-encoding", "UTF-8", "-cp", str(console), "-d", tmp,
                        f"src/main/java/{DOMAIN}/WclStorageEvidenceDecision.java",
                        f"src/test/java/{DOMAIN}/A05WclEvidenceDriver.java", str(SOURCE)],
                       cwd=root, check=True, timeout=90)
        run = subprocess.run(["java", "-ea", "-jar", str(console), "execute",
                              "--class-path", tmp, "--select-class", fqcn,
                              "--include-engine", "junit-jupiter", "--fail-if-no-tests",
                              "--reports-dir", tmp, "--details=summary", "--disable-banner"],
                             cwd=root, timeout=150)
        xml = Path(tmp) / "TEST-junit-jupiter.xml"
        cases = ET.parse(xml).getroot().findall(".//testcase")
        actual = sorted((c.get("classname"), c.get("name")) for c in cases)
        if actual != [(fqcn, f"catCase{i:04d}()") for i in range(1, len(selected) + 1)]:
            sys.exit("Unexpected, missing or duplicated A05 JUnit test identities")
        report.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(xml, report)
        return run.returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
