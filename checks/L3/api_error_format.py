#!/usr/bin/env python3
"""@rule STD-API-012.R1 — Mọi API trả lỗi theo RFC 7807.

Quét các file OpenAPI: mọi response 4xx và 5xx có khai nội dung phải dùng
content type application/problem+json.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _common import finish, openapi_documents, operations, resolve, target_dir  # noqa: E402

PROBLEM_JSON = "application/problem+json"


def main() -> int:
    target = target_dir(sys.argv)
    checked, violations = 0, []
    for file, doc in openapi_documents(target):
        for name, operation in operations(doc):
            responses = operation.get("responses")
            for code, response in (responses if isinstance(responses, dict) else {}).items():
                if not str(code).upper().startswith(("4", "5")):
                    continue
                checked += 1
                response = resolve(doc, response)
                content = response.get("content") if isinstance(response, dict) else None
                if not isinstance(content, dict) or PROBLEM_JSON not in content:
                    found = ", ".join(content) if isinstance(content, dict) and content else "không khai content"
                    violations.append(
                        f"{file.relative_to(target)}: {name} response {code} "
                        f"phải dùng {PROBLEM_JSON} (hiện: {found})"
                    )
    return finish("STD-API-012.R1", checked, violations)


if __name__ == "__main__":
    sys.exit(main())
