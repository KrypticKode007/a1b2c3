CXX = g++
CXXFLAGS = -std=c++11 -O2 -Wall
LDFLAGS = -lsqlite3 -pthread

all:
	$(CXX) $(CXXFLAGS) auren_ncc_engine.cpp $(LDFLAGS) -o auren_ncc_engine
