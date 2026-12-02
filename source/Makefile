# Torchlette Sans: build from Mulish and Mulish Italic and write the web fonts.
#
#   make release  the release files in ../fonts: ttf/ (the fourteen .ttf), webfonts/ (the same fonts as
#                 woff2) and variable/ (the wght/ital variable font, .ttf and .woff2, under both names)
#   make release-rebuild  clean rebuild of the release in BUILD_DIR/release without comparing with ../fonts
#   make check    clean rebuild of the release in BUILD_DIR, compared with ../fonts (release.py compare)
#   make check-web  clean rebuild of the app's subset woff2 in BUILD_DIR, compared byte for byte with WEB_REF
#   make          build/TorchletteSans-<style>.ttf for each of STYLES (seven weights, upright and italic) and the app's subset woff2 in WEB_DIR
#   make ttf      the .ttf only (no woff2 written)
#   make verify   HarfBuzz feature check (verify.py, verify_ss16.py, modules/verify_*.py) of each built font and of its web subset, and make fontbakery
#   make fontbakery  fontbakery check-universal on every built .ttf; fails on an error, an incomplete report or a FAIL outside fontbakery_gate.py's ALLOWED
#   make dist     the release download from the committed files, no font build: DIST_DIR/TorchletteSans-v<X.Y.Z>.zip and its SHA256SUMS
#   make deliver  the app's fonts from the released files, no font build: COURSE_PUBLIC/fonts (the web subsets of RELEASE_DIR/ttf)
#                 and COURSE_PUBLIC/sans/fonts (copies of RELEASE_DIR/webfonts)
#   make clean
#
# Variables (see modules/README.md):
#   MODULES=a,b | none   build with only these modules/*.py (default: all of them but MODULES_OFF)
#   BUILD_DIR=dir        where the .ttf, the Mulish instances and the check files go (default: build)
#   WEB_DIR=dir          where `make` writes the app's subset woff2 (default: BUILD_DIR/web)
#   RELEASE_DIR=dir      where `make release` writes, `make check` compares, and `make dist` and
#                        `make deliver` read the released fonts (default: ../fonts)
#   DIST_DIR=dir         where `make dist` writes the zip and SHA256SUMS (default: BUILD_DIR/dist)
#   COURSE_PUBLIC=dir    the app's web/public folder, which `make deliver` writes into; it must exist
#                        (default: ../../torchlette/web/public)
#   WEB_REF=dir          the app's committed subset woff2 that `make check-web` compares with
#                        (default: ../../torchlette/web/public/fonts, the torchlette repository beside this one)
#   LEVELS_DIR=dir       the app's lesson prose, which `make verify` has verify_ss16.py shape when it
#                        is there (default: ../../torchlette/web/levels)
#
# The font version (name ID 5, head.fontRevision) is the one line in VERSION, such as
# 0.504 for release v0.5.4; set it there once per release, and move ../CHANGELOG.md's
# Unreleased notes under the release's heading (the notes the release publishes). `make dist` names the release
# from it: the first digit after the point is the minor version, the last two the patch
# (0.504 is v0.5.4, 0.510 is v0.5.10).
#
# Tool versions are pinned so that a rebuild is byte-identical.

.DEFAULT_GOAL := all

PY     := uv run -q --no-project --python 3.12 --with fonttools==4.68.0 --with skia-pathops==0.9.2 --with brotli==1.2.1 --with ttfautohint-py==0.6.1 python
PYHB   := uv run -q --no-project --python 3.12 --with fonttools==4.68.0 --with uharfbuzz==0.57.0 --with skia-pathops==0.9.2 python
SUBSET := uv run -q --no-project --python 3.12 --with fonttools==4.68.0 --with brotli==1.2.1 pyftsubset
FB     := uv run -q --no-project --python 3.12 --with fontbakery==1.1.0 fontbakery

# The variable sources, upright and italic. Make reads the brackets in their names as
# a glob, so recipes quote VF and VFI and prerequisites name the vendored fonts through
# a wildcard.
VF     := mulish/Mulish[wght].ttf
VFI    := mulish/Mulish-Italic[wght].ttf
VF_DEP := $(wildcard mulish/*.ttf)
# the greek and african modules' source fonts (see README, "Greek sources"); notosans/*.ttf
# holds the african module's NotoSans-AfricanSubset-<weight>.ttf
REF_DEP := $(wildcard commissioner/*.ttf notosans/*.ttf notosansmath/*.ttf notosansmath/OFL.txt)
NORMAL_HELPER_DEPS := $(sort $(wildcard modules/_*.py mathitalic_references.py))

LATIN_WIDTH ?= 0.95
BUILD_DIR := build
WIDTH_STAMP := $(BUILD_DIR)/.latin-width
WEB_DIR   := $(BUILD_DIR)/web
RELEASE_DIR := ../fonts
DIST_DIR    := $(BUILD_DIR)/dist
COURSE_PUBLIC := ../../torchlette/web/public
# the torchlette app's committed subset woff2 and its lesson prose, in a clone of the
# torchlette repository beside this one; verify_ss16.py shapes the prose when it is there
WEB_REF    := ../../torchlette/web/public/fonts
LEVELS_DIR := ../../torchlette/web/levels
LEVELS     := $(wildcard $(LEVELS_DIR))

# Modules: every modules/*.py but verify_*.py and _*.py, in sorted order, less
# MODULES_OFF; MODULES picks a subset (a comma list, or none) and may name a module
# that MODULES_OFF holds back. Each built font records the selection in
# $(BUILD_DIR)/modules.txt, which changes only when the selection does.
# Greek and mathitalic are explicitly included in the approved release default.
MODULES_OFF  :=
# Approved release default modules.
MODULES_DEFAULT := african boxdrawing codekeys currency cyrillic fleurons fraktur games graphnodes greek kern kern_apos latin_gaps lnum logic math_table mathglyphs mathitalic mathletters mathnotation meta otfeatures petitecaps punctuation sigmoid supsub symbols tensordiagram ui vector
comma        := ,
empty        :=
space        := $(empty) $(empty)
rparen       := )
MODULE_FILES := $(sort $(filter-out modules/verify_%.py modules/_%.py,$(wildcard modules/*.py)))
ifeq ($(strip $(MODULES)),none)
MODULES_ON :=
else ifeq ($(strip $(MODULES)),)
MODULES_ON := $(filter-out $(MODULES_OFF),$(MODULES_DEFAULT))
else
MODULES_ON := $(sort $(subst $(comma), ,$(MODULES)))
endif
MODULE_STAMP := $(BUILD_DIR)/modules.txt
# what build.py gets: the selection itself, so MODULES_OFF reaches it too
MODULES_ARG  := $(if $(MODULES_ON),$(subst $(space),$(comma),$(strip $(MODULES_ON))),none)

# The styles and the Mulish wght each is built from: stems 66, 92 and 119 units,
# 1.39 and 1.80 times Regular's (see README); Light, Medium, ExtraBold and Black
# continue the progression at stems 50, 79, 141 and 163. Each weight has an italic,
# built from Mulish Italic at the same wght (build.py unslants it, draws, and reslants).
UPRIGHTS       := Light Regular Medium SemiBold Bold ExtraBold Black
ITALICS        := LightItalic Italic MediumItalic SemiBoldItalic BoldItalic ExtraBoldItalic BlackItalic
STYLES         := $(UPRIGHTS) $(ITALICS)
WGHT_Light     := 242
WGHT_Regular   := 324
WGHT_Medium    := 388
WGHT_SemiBold  := 510
WGHT_Bold      := 675
WGHT_ExtraBold := 762
WGHT_Black     := 845
WGHT_LightItalic     := $(WGHT_Light)
WGHT_Italic          := $(WGHT_Regular)
WGHT_MediumItalic    := $(WGHT_Medium)
WGHT_SemiBoldItalic  := $(WGHT_SemiBold)
WGHT_BoldItalic      := $(WGHT_Bold)
WGHT_ExtraBoldItalic := $(WGHT_ExtraBold)
WGHT_BlackItalic     := $(WGHT_Black)
# the static instance a style starts from: Mulish-<wght>.ttf, or MulishItalic-<wght>.ttf
STATIC = $(BUILD_DIR)/Mulish$(if $(findstring Italic,$(1)),Italic,)-$(WGHT_$(1)).ttf
TTFS   := $(foreach s,$(STYLES),$(BUILD_DIR)/TorchletteSans-$(s).ttf)
WEBS   := $(foreach s,$(STYLES),$(WEB_DIR)/TorchletteSans-$(s).woff2)

# What the app needs: Latin, Latin-1, Latin Extended A, B and Additional, IPA and
# spacing modifiers, combining marks, general punctuation, super- and subscripts,
# currency, letterlike symbols, arrows, mathematical operators, geometric shapes,
# the angle brackets and the fi/fl ligatures; the modules' phonetic modifier
# letters, Latin Extended-C's subscript j and modifier V, miscellaneous technical
# symbols and the supplemental arrows; the ui module's ★ ✓ ✗ (U+2605, U+2713,
# U+2717), which the app's interface shows, and ☆ (U+2606) beside ★; the symbols
# module's ⬑ (U+2B11), the app's reply arrow. Exact additions from the selected
# module contracts follow below; existing ranges and math-italic inputs remain.
UNICODES := U+0000-00FF,U+0100-024F,U+0250-02FF,U+0300-036F,U+0370-03FF,U+1E00-1EFF,U+2000-206F,U+2070-209F,U+20A0-20CF,U+2100-214F,U+2190-21FF,U+2200-22FF,U+25A0-25FF,U+27C0-27EF,U+FB00-FB06,U+1D2C-1D6A,U+1D9C-1DBF,U+2C7C-2C7D,U+2300-23FF,U+27F0-27FF,U+2900-297F,U+2605-2606,U+2713,U+2717,U+2B11,U+1D434-1D467,U+1D6A4-1D6A5,U+1D6E2-1D71B

# Exact encoded contracts of the selected modules; no inferred whole blocks.
# boxdrawing: 19 light, rounded, heavy, and double line characters.
UNICODES := $(UNICODES),U+2500-2503,U+250C,U+2510,U+2514,U+2518,U+251C,U+2524,U+252C,U+2534,U+253C,U+2550-2551,U+256D-2570
# Assigned double-struck lowercase additions.
UNICODES := $(UNICODES),U+1D552-1D56B
# Assigned script lowercase additions; Unicode holes remain unmapped.
UNICODES := $(UNICODES),U+1D4B6-1D4B9,U+1D4BB,U+1D4BD-1D4C3,U+1D4C5-1D4CF

# mathnotation: 18 additional encoded characters from the selected source contract.
UNICODES := $(UNICODES),U+1D49C,U+1D49E-1D49F,U+1D4A2,U+1D4A5-1D4A6,U+1D4A9-1D4AC,U+1D4AE-1D4B5
# fraktur: 47 additional encoded characters from the selected source contract.
UNICODES := $(UNICODES),U+1D504-1D505,U+1D507-1D50A,U+1D50D-1D514,U+1D516-1D51C,U+1D51E-1D537
# symbols+mathletters+mathnotation: 29 additional encoded characters from the selected source contract.
UNICODES := $(UNICODES),U+1D538-1D539,U+1D53B-1D53E,U+1D540-1D544,U+1D546,U+1D54A-1D550,U+1D7D8-1D7E1
# cyrillic: 236 additional encoded characters from the selected source contract.
UNICODES := $(UNICODES),U+0400-045F,U+0462-0463,U+046A-046B,U+0472-0475,U+048A-04A5,U+04A8-04FF,U+0510-0513,U+051A-051D,U+0524-0529,U+052E-052F
# latin_gaps: 17 additional encoded characters from the selected source contract.
UNICODES := $(UNICODES),U+2150-215F,U+2189
# mathnotation: 3 additional encoded characters from the selected source contract.
UNICODES := $(UNICODES),U+2AAF-2AB0,U+2AEB
# logic: 1 additional encoded characters from the selected source contract.
UNICODES := $(UNICODES),U+2621
# codekeys: 15 additional encoded characters from the selected source contract.
UNICODES := $(UNICODES),U+2423,U+2581-2588,U+2669-266B,U+266D-266F
# games: 29 additional encoded characters from the selected source contract.
UNICODES := $(UNICODES),U+2609,U+263D,U+2641,U+2654-265F,U+2680-2689,U+26C0-26C3
# ui: 20 additional encoded characters from the selected source contract.
UNICODES := $(UNICODES),U+2460-2473
# tensordiagram: 8 additional encoded characters from the selected source contract.
UNICODES := $(UNICODES),U+EE00-EE07
# mathglyphs: U+20D7, the combining right arrow above (KaTeX's \vec).
UNICODES := $(UNICODES),U+20D7
# mathglyphs: the n-ary circled operators and ⨄ ⨆ (U+2A00-2A02, U+2A04, U+2A06).
UNICODES := $(UNICODES),U+2A00-2A06
# fleurons: 33 additional encoded characters from the selected source contract.
UNICODES := $(UNICODES),U+2619,U+261C,U+261E,U+2766-2767,U+E900-E915,U+E920-E925
# symbols: the zero width no-break space, beside the spaces and joiners U+2000-206F keeps.
UNICODES := $(UNICODES),U+FEFF
# punctuation: the reversed question mark and the two- and three-em dashes (Supplemental Punctuation).
UNICODES := $(UNICODES),U+2E2E,U+2E3A-2E3B
# african: the saltillo Ꞌ ꞌ and the turned T Ʇ (Latin Extended-D); its other 35 letters are in U+0100-024F and U+0250-02FF.
UNICODES := $(UNICODES),U+A78B-A78C,U+A7B1

# The web subset keeps only the features in web_features.txt (what browsers apply by
# default and what the app turns on); the .ttf keeps them all.
WEB_FEATURES := $(shell grep -v '^\#' web_features.txt | paste -sd, -)

.SECONDEXPANSION:
# Math italic uses matched, source-bound references in this release. The
# reference fonts are explicit ordinary Make prerequisites, never module recursion.
MATHITALIC_ON := $(filter mathitalic,$(MODULES_ON))
MATHITALIC_ENV :=
ifneq ($(MATHITALIC_ON),)
# (not for clean, dist and deliver alone, which build no font)
ifneq ($(if $(MAKECMDGOALS),$(filter-out clean dist deliver,$(MAKECMDGOALS)),all),)
ifeq ($(filter greek,$(MODULES_ON)),)
$(error mathitalic requires an explicit Greek selection; default Greek policy is unchanged)
endif
MATHITALIC_REF_MODULES := $(filter-out mathitalic,$(MODULES_ON))
MATHITALIC_REF_ARG := $(subst $(space),$(comma),$(strip $(MATHITALIC_REF_MODULES)))
MATHITALIC_INPUTS := $(BUILD_DIR)/mathitalic-reference-inputs.json
MATHITALIC_EPOCH := $(shell LATIN_WIDTH=1 $(PY) mathitalic_references.py epoch --root . --modules '$(MATHITALIC_REF_ARG)' --record '$(MATHITALIC_INPUTS)')
ifeq ($(strip $(MATHITALIC_EPOCH)),)
$(error unable to bind mathitalic reference source/config/tool epoch)
endif
mathitalic_style = $(if $(filter Regular Italic,$(1)),Italic,$(if $(filter %Italic,$(1)),$(1),$(1)Italic))
MATHITALIC_REF_STYLES := $(sort $(foreach s,$(STYLES),$(call mathitalic_style,$(s))))
MATHITALIC_REF_DIR := $(BUILD_DIR)/mathitalic-references/$(MATHITALIC_EPOCH)
MATHITALIC_REFS := $(foreach s,$(MATHITALIC_REF_STYLES),$(MATHITALIC_REF_DIR)/TorchletteSans-$(s).ttf)
MATHITALIC_MANIFEST := $(MATHITALIC_REF_DIR)/references.json
# Retain reference-only donor instances: reuse receipts also bind their bytes.
.SECONDARY: $(foreach s,$(MATHITALIC_REF_STYLES),$(call STATIC,$(s)))
MATHITALIC_ENV := MATHITALIC_REFERENCE_MANIFEST='$(abspath $(MATHITALIC_MANIFEST))' MATHITALIC_SOURCE_EPOCH='$(MATHITALIC_EPOCH)'
$(MATHITALIC_REF_DIR)/TorchletteSans-%.ttf: build.py $$(call STATIC,$$*) $(MATHITALIC_INPUTS) $(VF_DEP) $(REF_DEP) $(MODULE_FILES) $(NORMAL_HELPER_DEPS)
	@mkdir -p $(dir $@)
	LATIN_WIDTH=1 MODULES='$(MATHITALIC_REF_ARG)' $(PY) build.py $(call STATIC,$*) $@ $(WGHT_$*) $*
	LATIN_WIDTH=1 $(PY) mathitalic_references.py record-ref --inputs '$(MATHITALIC_INPUTS)' --font '$@' --style '$*' --donor '$(call STATIC,$*)'
$(MATHITALIC_MANIFEST): $(MATHITALIC_REFS) FORCE
	LATIN_WIDTH=1 $(PY) mathitalic_references.py manifest --inputs '$(MATHITALIC_INPUTS)' --directory '$(MATHITALIC_REF_DIR)' --styles $(MATHITALIC_REF_STYLES) --output '$@'
$(TTFS): $(MATHITALIC_MANIFEST)
endif
endif

SUBSET_FLAGS = --unicodes='$(UNICODES)' --layout-features='$(WEB_FEATURES)' --name-IDs='*' --name-languages='*' \
	--notdef-outline --recalc-average-width --no-hinting --flavor=woff2

.PHONY: all ttf verify fontbakery release release-rebuild check check-web dist deliver deliver-dirs clean FORCE
all: $(WEBS)
ttf: $(TTFS)

$(BUILD_DIR)/Mulish-%.ttf: instance.py $(VF_DEP)
	@mkdir -p $(BUILD_DIR)
	$(PY) instance.py "$(VF)" $* $@

$(BUILD_DIR)/MulishItalic-%.ttf: instance.py $(VF_DEP)
	@mkdir -p $(BUILD_DIR)
	$(PY) instance.py "$(VFI)" $* $@

$(WIDTH_STAMP): FORCE
	@mkdir -p $(BUILD_DIR)
	@echo '$(LATIN_WIDTH)' | cmp -s - $@ || echo '$(LATIN_WIDTH)' > $@

$(MODULE_STAMP): FORCE
	@mkdir -p $(BUILD_DIR)
	@echo '$(MODULES_ON)' | cmp -s - $@ || echo '$(MODULES_ON)' > $@

$(BUILD_DIR)/TorchletteSans-%.ttf: build.py VERSION $$(call STATIC,$$*) $(VF_DEP) $(REF_DEP) $(MODULE_FILES) $(NORMAL_HELPER_DEPS) $(MODULE_STAMP) latin_width.py $(WIDTH_STAMP)
	$(if $(MATHITALIC_ON),LATIN_WIDTH=1 $(PY) mathitalic_references.py guard --inputs '$(MATHITALIC_INPUTS)' --manifest '$(MATHITALIC_MANIFEST)' --style '$*',:)
	$(MATHITALIC_ENV) LATIN_WIDTH='$(LATIN_WIDTH)' MODULES='$(MODULES_ARG)' $(PY) build.py $(call STATIC,$*) $@ $(WGHT_$*) $*

$(WEB_DIR)/TorchletteSans-%.woff2: $(BUILD_DIR)/TorchletteSans-%.ttf web_features.txt
	@mkdir -p $(dir $@)
	$(SUBSET) $< $(SUBSET_FLAGS) --output-file=$@
	@ls -l $@

# Each full font, then its web subset (as a .ttf that keeps glyph names, which the
# shipped woff2 drops; the glyphs and layout tables are the same), each against
# stock Mulish (Mulish Italic for an italic style) at the same wght for Mulish's own
# features; then ss16 (the prose ligatures) on each, with the lesson prose in
# LEVELS_DIR for the full font; then each built module's
# modules/verify_<name>.py, if it has one, on both.
# The subset runs have TS_WEB_SUBSET=1: the scripts skip the checks of features that
# web_features.txt leaves out (webfeatures.py). The full font's checks are complete.
verify: fontbakery verify.py verify_ss16.py webfeatures.py web_features.txt $(TTFS) $(foreach s,$(STYLES),$(call STATIC,$(s)))
	@set -e; for s in $(STYLES); do \
	  case $$s in $(foreach t,$(STYLES),$(t)$(rparen) st=$(call STATIC,$(t));;) esac; \
	  echo "== $$s ($$st)"; \
	  MULISH_STATIC=$$st $(PYHB) verify.py $(BUILD_DIR)/TorchletteSans-$$s.ttf ss04 ss05 ss06 ss07; \
	  $(SUBSET) $(BUILD_DIR)/TorchletteSans-$$s.ttf $(subst --flavor=woff2,--glyph-names,$(SUBSET_FLAGS)) --output-file=$(BUILD_DIR)/web-subset-$$s.ttf; \
	  TS_WEB_SUBSET=1 MULISH_STATIC=$$st $(PYHB) verify.py $(BUILD_DIR)/web-subset-$$s.ttf ss04 ss05 ss06 ss07; \
	  $(PYHB) verify_ss16.py $(BUILD_DIR)/TorchletteSans-$$s.ttf $(LEVELS); \
	  TS_WEB_SUBSET=1 $(PYHB) verify_ss16.py $(BUILD_DIR)/web-subset-$$s.ttf; \
	  for m in $(MODULES_ON); do \
	    if [ -f modules/verify_$$m.py ]; then \
	      echo "-- module $$m"; \
	      $(MATHITALIC_ENV) MULISH_STATIC=$$st $(PYHB) modules/verify_$$m.py $(BUILD_DIR)/TorchletteSans-$$s.ttf $$s full; \
	      $(MATHITALIC_ENV) TS_WEB_SUBSET=1 MULISH_STATIC=$$st $(PYHB) modules/verify_$$m.py $(BUILD_DIR)/web-subset-$$s.ttf $$s subset; \
	    fi; \
	  done; \
	done

# fontbakery's universal profile on the full fonts together (so its family
# checks run too), offline, about 30 s. The reports go to $(BUILD_DIR)/fontbakery.{json,md}.
# fontbakery_gate.py gets fontbakery's exit status with the report and fails the
# target on an operational error, an incomplete report, or any FAIL, FATAL or ERROR
# but the known open checks it allows (each with its reason); then
# verify_fontbakery_gate.py checks that the gate rejects broken runs. The warning
# silenced is fontbakery failing to import a Google Fonts module that
# check-universal does not use.
fontbakery: fontbakery_gate.py verify_fontbakery_gate.py $(TTFS)
	@rm -f $(BUILD_DIR)/fontbakery.json $(BUILD_DIR)/fontbakery.md
	status=0; PYTHONWARNINGS=ignore::UserWarning $(FB) check-universal --skip-network --auto-jobs --succinct --loglevel FAIL \
	  --json $(BUILD_DIR)/fontbakery.json $(TTFS) || status=$$?; \
	$(PY) fontbakery_gate.py $$status $(BUILD_DIR)/fontbakery.json $(TTFS) --markdown $(BUILD_DIR)/fontbakery.md
	$(PY) verify_fontbakery_gate.py $(BUILD_DIR)/fontbakery.json $(TTFS)

# The release, as published: each .ttf as built; the same font, whole, as woff2
# (release.py woff2, which keeps the .ttf's timestamp, so the bytes repeat); and the
# variable font that variable.py makes from the fourteen .ttf (about 9 minutes), under
# both of the names the releases have used. All fourteen styles are needed.
VAR_DIR := $(BUILD_DIR)/variable
$(VAR_DIR)/TorchletteSans-Variable.ttf: variable.py $(TTFS)
	@test "$(sort $(STYLES))" = "$(sort $(UPRIGHTS) $(ITALICS))" || { echo 'the variable font needs all fourteen STYLES'; exit 1; }
	@rm -rf $(VAR_DIR) $(BUILD_DIR)/variable-work; mkdir -p $(VAR_DIR)
	$(PY) variable.py --masters $(BUILD_DIR) --output $@ --woff2 $(VAR_DIR)/TorchletteSans-Variable.woff2 \
	  --work-dir $(BUILD_DIR)/variable-work --report $(VAR_DIR)/report.json
release: release.py $(TTFS) $(VAR_DIR)/TorchletteSans-Variable.ttf
	@mkdir -p $(RELEASE_DIR)/ttf $(RELEASE_DIR)/webfonts $(RELEASE_DIR)/variable
	@set -e; for s in $(STYLES); do \
	  cp $(BUILD_DIR)/TorchletteSans-$$s.ttf $(RELEASE_DIR)/ttf/; \
	  $(PY) release.py woff2 $(BUILD_DIR)/TorchletteSans-$$s.ttf $(RELEASE_DIR)/webfonts/TorchletteSans-$$s.woff2; \
	done
	@set -e; for n in TorchletteSans-Variable TorchletteSansVariable; do \
	  cp $(VAR_DIR)/TorchletteSans-Variable.ttf $(RELEASE_DIR)/variable/$$n.ttf; \
	  cp $(VAR_DIR)/TorchletteSans-Variable.woff2 $(RELEASE_DIR)/variable/$$n.woff2; \
	done
	@ls -l $(RELEASE_DIR)/ttf $(RELEASE_DIR)/webfonts $(RELEASE_DIR)/variable

# A clean rebuild of the release in BUILD_DIR/release without comparing with RELEASE_DIR.
release-rebuild:
	rm -rf $(BUILD_DIR)
	$(MAKE) --no-print-directory release RELEASE_DIR=$(BUILD_DIR)/release

# A clean rebuild of the release in BUILD_DIR, compared file by file with RELEASE_DIR:
# the .ttf and the variable font byte for byte, the woff2 byte for byte or, for the web
# fonts of v0.5.7 and before (written with the time of writing), table by table.
check: release-rebuild
	$(PY) release.py compare $(BUILD_DIR)/release $(RELEASE_DIR)

# A clean rebuild of the app's subset woff2 in BUILD_DIR, compared byte for byte with
# the committed ones in WEB_REF.
check-web:
	rm -rf $(BUILD_DIR)
	$(MAKE) --no-print-directory all WEB_DIR=$(BUILD_DIR)/web-check
	@status=0; for s in $(STYLES); do \
	  if cmp $(BUILD_DIR)/web-check/TorchletteSans-$$s.woff2 $(WEB_REF)/TorchletteSans-$$s.woff2; \
	  then echo "identical: $$s"; else status=1; fi; \
	done; exit $$status

# The release download, from the committed files and no build: OFL.txt and licenses/
# from the repository, the fonts in RELEASE_DIR (ttf/, webfonts/, variable/) and the
# specimen PDF of this version, all in the one folder TorchletteSans-v<X.Y.Z>, zipped by
# release.py zip with sorted entries and fixed dates and permissions, so the bytes and
# the SHA-256 repeat; and SHA256SUMS, as shasum -a 256 writes it.
RELEASE_TAG = v$(shell sed -E 's/^([0-9]+)\.([0-9])0?([0-9]+)$$/\1.\2.\3/' VERSION)
RELEASE_NAME = TorchletteSans-$(RELEASE_TAG)
SPECIMEN = ../specimen/$(RELEASE_NAME)-specimen.pdf
dist: release.py VERSION
	@echo '$(RELEASE_TAG)' | grep -Eq '^v[0-9]+\.[0-9]\.[0-9]+$$' || { echo 'VERSION is not like 0.504'; exit 1; }
	@test -f $(SPECIMEN) || { echo 'make dist: no specimen PDF for $(RELEASE_TAG): $(SPECIMEN) is missing'; exit 1; }
	@mkdir -p $(DIST_DIR)
	$(PY) release.py zip $(DIST_DIR)/$(RELEASE_NAME).zip $(RELEASE_NAME) ../OFL.txt ../licenses $(RELEASE_DIR) $(SPECIMEN)
	cd $(DIST_DIR) && shasum -a 256 $(RELEASE_NAME).zip > SHA256SUMS
	@cat $(DIST_DIR)/SHA256SUMS

# The fonts the app vendors, from the released files and no build: in COURSE_PUBLIC/fonts
# the web subset of each released .ttf, cut as `make` cuts it from a built one; in
# COURSE_PUBLIC/sans/fonts a copy of each released whole-font woff2. Written every time.
DELIVER_SUBSETS := $(foreach s,$(STYLES),$(COURSE_PUBLIC)/fonts/TorchletteSans-$(s).woff2)
DELIVER_COPIES  := $(foreach s,$(STYLES),$(COURSE_PUBLIC)/sans/fonts/TorchletteSans-$(s).woff2)
deliver: $(DELIVER_SUBSETS) $(DELIVER_COPIES)
deliver-dirs:
	@test -d $(COURSE_PUBLIC) || { echo 'make deliver: COURSE_PUBLIC $(COURSE_PUBLIC) is not a folder'; exit 1; }
	@mkdir -p $(COURSE_PUBLIC)/fonts $(COURSE_PUBLIC)/sans/fonts
$(DELIVER_SUBSETS): $(COURSE_PUBLIC)/fonts/TorchletteSans-%.woff2: $(RELEASE_DIR)/ttf/TorchletteSans-%.ttf web_features.txt FORCE | deliver-dirs
	$(SUBSET) $< $(SUBSET_FLAGS) --output-file=$@
$(DELIVER_COPIES): $(COURSE_PUBLIC)/sans/fonts/TorchletteSans-%.woff2: $(RELEASE_DIR)/webfonts/TorchletteSans-%.woff2 FORCE | deliver-dirs
	cp $< $@

clean:
	rm -rf $(BUILD_DIR)
