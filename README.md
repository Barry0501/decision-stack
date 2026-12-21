# decision-stack

Kho quyết định phân cấp 5 layer, trong đó layer thấp thắng khi xung đột. Mỗi
quyết định là một file Markdown có front matter YAML, và CI kiểm tra cấu trúc
như kiểm tra code.

Repo này mới hiện thực **bước 1** của lộ trình: cấu trúc thư mục, schema, kiểm
tra layer và `depends_on`.

## Cấu trúc

```text
decisions/
├── L1-invariants/     INV-001-...md         điều luôn đúng, không có ngoại lệ
├── L2-principles/     PRN-001-...md         nguyên tắc kiến trúc
├── L3-standards/      <nhóm>/STD-API-012-...md   chuẩn dùng chung
├── L4-specs/          <module>/SPEC-ORD-004-...md   spec của module
└── L5-local/          <module>/LOC-ORD-021-...md    quyết định cục bộ
schemas/decision.schema.json     schema của front matter
tools/decisions_validate.py      validator
tests/                           test của validator
.github/workflows/decisions.yml  CI
.pre-commit-config.yaml          hook pre-commit
```

Layer được suy ra từ thư mục. Front matter vẫn khai `layer` để người đọc thấy
ngay, nhưng validator báo lỗi nếu hai nơi lệch nhau, và mọi kiểm tra
`depends_on` dùng layer của thư mục.

Các file trong `decisions/` hiện là quyết định mẫu lấy từ tài liệu thiết kế.
Thay chúng bằng quyết định thật của dự án.

## Chạy

```bash
pip install -r requirements.txt
```

```bash
python tools/decisions_validate.py
```

```bash
python -m unittest discover -s tests
```

Validator thoát với mã 0 khi hợp lệ, 1 khi có lỗi, 2 khi không chạy được. Trên
GitHub Actions nó tự in annotation để lỗi hiện ngay trên file trong PR.

## Viết một quyết định

```yaml
---
id: STD-API-012
title: Định dạng lỗi API
layer: 3                      # phải khớp thư mục
status: accepted              # draft | accepted | superseded | deprecated
owners: [platform-team]
scope: [api]                  # "*" nếu áp dụng toàn hệ thống
depends_on: [INV-002, PRN-001]
review_by: 2027-06-30
rules:
  - id: STD-API-012.R1
    subject: api.error.format
    modality: MUST            # MUST | MUST_NOT | SHOULD | VALUE
    value: "RFC7807 problem+json"
---
Mô tả bằng văn xuôi, lý do, ví dụ.
```

| Layer | Thư mục | Tiền tố ID |
| --- | --- | --- |
| L1 | `L1-invariants` | `INV-` |
| L2 | `L2-principles` | `PRN-` |
| L3 | `L3-standards` | `STD-` |
| L4 | `L4-specs` | `SPEC-` |
| L5 | `L5-local` | `LOC-` |

ID có dạng `<tiền tố>[-<NHÓM>]-<3 chữ số>`, và tên file bắt đầu bằng ID.

## Validator kiểm tra gì

| Mã | Quy tắc |
| --- | --- |
| `FRONTMATTER` | File có front matter YAML đọc được |
| `SCHEMA` | Front matter đúng schema: đủ trường bắt buộc, không có trường lạ, `depends_on` bắt buộc từ L2 trở lên, `superseded_by` bắt buộc khi `status: superseded`, rule `VALUE` phải có `value` |
| `LOCATION` | File nằm trong một trong 5 thư mục layer |
| `LAYER` | `layer` khai báo khớp thư mục |
| `ID_PREFIX` | Tiền tố ID khớp layer |
| `FILENAME` | Tên file bắt đầu bằng ID |
| `ID_DUPLICATE` | ID không trùng |
| `RULE_ID` | ID rule có dạng `<ID quyết định>.R<n>`, không trùng trong file |
| `DEP_UNKNOWN` | `depends_on` trỏ tới ID tồn tại |
| `DEP_SELF` | Không tự phụ thuộc |
| `DEP_LAYER` | `depends_on` chỉ trỏ tới layer thấp hơn hoặc bằng |
| `DEP_SUPERSEDED` | Không phụ thuộc quyết định đã `superseded` |
| `DEP_CYCLE` | Đồ thị `depends_on` không có vòng |
| `SUPERSEDED_BY` | `superseded_by` trỏ tới ID tồn tại, khác chính nó |

## Chưa làm ở bước 1

- `CODEOWNERS` và quy trình sửa L1, L2 (bước 2).
- Waiver có hạn, `waivers/` và `schemas/waiver.schema.json` (bước 3).
- Cưỡng chế `check`: trường này đã có trong schema nhưng validator chưa kiểm
  tra file tồn tại hay chạy nó, và L1 chưa bị bắt buộc có `check` (bước 4).
- Phát hiện xung đột theo `subject`, sinh `generated/effective-rules`, phân
  loại layer tự động, kiểm tra `review_by` quá hạn (bước 5).
# decision-stack
