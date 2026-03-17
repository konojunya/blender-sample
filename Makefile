BLENDER := /Applications/Blender.app/Contents/MacOS/Blender
ROOT := $(CURDIR)
RENDER_DIR := $(ROOT)/renders
APPLE_RENDER := $(RENDER_DIR)/apple.png

.PHONY: apple
apple:
	@mkdir -p "$(RENDER_DIR)"
	@APPLE_RENDER_PATH="$(APPLE_RENDER)" "$(BLENDER)" \
		--background "$(ROOT)/main.blend" \
		--python "$(ROOT)/scripts/create_apple.py" \
		--python "$(ROOT)/scripts/render_apple.py"
	@printf 'Rendered %s\n' "$(APPLE_RENDER)"
