# docs/report: báo cáo cuối kỳ (LaTeX, dựa trên template HCMUT)

Đề bài CO4031: nộp **23:00 20/12/2026**. Build: `make report` (cần `pdflatex`, `latexmk`, `bibtex`, `pygmentize` cho `minted`; Overleaf dùng được vì có `.latexmkrc`).

## Cấu trúc: template của nhóm → chương bắt buộc của đề

| Chương (đề bài 3.4.ii) | File | Từ mục nào của template |
| --- | --- | --- |
| 1 Introduction | `content/01_introduction.tex` | 01 Introduction (bỏ mục lặp "Objective and Scope") |
| 2 Business problem definition | `content/02_business_problem/` | **mới**; 3 yếu tố đề yêu cầu (context, decision makers, goals) |
| 3 Proposed solution | `content/03_proposed_solution/` | 02 Theory + 03 Dataset + 04 Architecture + 06 Tech stacks |
| 4 Application development | `content/04_application/` | 05 Data Analysis & BI |
| 5 Evaluation | `content/05_evaluation/` | tách từ 07 Conclusion and Evaluation |
| 6 Conclusion | `content/06_conclusion.tex` | 07 (fulfillment, findings, limitations, future work) |
| References | `style/references.bib` | thay `concurrency_refs.bib` (của đề tài DBMS) |
| Appendix 1 Teamwork report (**bắt buộc**) | `content/appendices/a1_teamwork.tex` | **mới**; Appendix 2–5 là setup, dashboard, rules/KPI, data dictionary |

Mỗi chương nhiều người viết được tách thành **1 file / section, 1 người sở hữu** (ghi đầu file), theo quy ước của `PROJECT_PLAN.md` 2.5. Chương 1 và 6 là một file.

## Thư mục

```
main.tex  Makefile  .latexmkrc  check_report.sh
style/       template (include, cover, header_footer, member, report_helpers) + references.bib
content/     chương và phụ lục
image/       assets/ (template) · ch02…ch05/ · diagrams_src/
teamwork/    ghi chép họp → tổng hợp vào Appendix 1
slides/      inclass/ và final/ (dàn ý, nguồn)
video/       kịch bản, checklist quay
submission/  file nộp theo số nhóm + check_submission.sh
```

## Quy ước làm việc

- Chỗ chưa viết hiện `\TODO{...}` màu đỏ khi `\drafttrue` (trong `main.tex`). Khi nộp: `\draftfalse`.
- Hình khai báo bằng `\NaviEdFigure{đường-dẫn}{chú thích}{nhãn}`: thiếu file thì hiện ô giữ chỗ, không vỡ build.
- `make check` (hoặc `./check_report.sh`) báo TODO còn lại, hình thiếu, `\drafttrue`; dùng trước khi nộp.
- Trọng số chấm: Application 50% → chương 4, 5.4 và video phải cho thấy Power BI tương tác (slicer, drill-down) giải đúng câu hỏi từng decision maker.
