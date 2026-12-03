CXX = g++
CXXFLAGS = -std=c++11 -O2 -Wall
LDFLAGS = -lsqlite3 -pthread

.PHONY: all test verify-release

all:
	$(CXX) $(CXXFLAGS) auren_ncc_engine.cpp $(LDFLAGS) -o auren_ncc_engine

test: all
	$(CXX) $(CXXFLAGS) tests/test_ncc_engine.cpp -o tests/test_ncc_engine
	./tests/test_ncc_engine

verify-release:
	$(if $(wildcard .venv/bin/python),.venv/bin/python,python3) -m pytest -q
	$(MAKE) test
