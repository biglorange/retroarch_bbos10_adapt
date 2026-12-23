.PHONY: check-env setup build all
check-env:
	./build.sh check
setup:
	./build.sh setup
build:
	./build.sh build
all:
	./build.sh all
