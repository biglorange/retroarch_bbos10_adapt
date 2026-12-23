.PHONY: check-env setup build test all release
check-env:
	./build.sh check
setup:
	./build.sh setup
build:
	./build.sh build
test:
	./build.sh test
all:
	./build.sh all
release:
	./build.sh release $(RELEASE_ARGS)
