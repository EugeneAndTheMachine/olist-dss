# Build: make report          →  build/main.pdf   (latexmk + pdflatex + bibtex + pygments for minted)
#        make submit GROUP=01 →  submission/G01_final_report.pdf
GROUP ?= 01

.PHONY: report submit check clean
report:
	latexmk -pdf -outdir=build main.tex

submit: report check
	cp build/main.pdf submission/G$(GROUP)_final_report.pdf
	@echo "Copied. Run: GROUP=$(GROUP) submission/check_submission.sh final"

# Fails (exit 1) while placeholders remain: TODO notes, missing images, empty sections
check:
	@./check_report.sh

clean:
	latexmk -C -outdir=build
	rm -rf build
