#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <iostream>
#include <string>

static std::string runCommand(const std::string& cmd) {
    FILE* pipe = popen(cmd.c_str(), "r");
    assert(pipe != nullptr);
    std::string result;
    int ch;
    while ((ch = std::fgetc(pipe)) != EOF) {
        result.push_back(static_cast<char>(ch));
    }
    int status = pclose(pipe);
    assert(status == 0);
    return result;
}

int main() {
    std::cout << "[TEST 1] Verifying --json CLI output structure...\n";
    std::string out = runCommand("./auren_ncc_engine --json \"Unit test stimulus\"");
    std::cout << "Output: " << out;

    bool hasPowered = (out.find("\"powered\":true") != std::string::npos) ||
                      (out.find("\"powered\":false") != std::string::npos);
    assert(hasPowered);
    assert(out.find("\"brainstem_arousal\":") != std::string::npos);
    assert(out.find("\"thalamic_gated_count\":") != std::string::npos);
    assert(out.find("\"claustrum_sync\":") != std::string::npos);
    assert(out.find("\"Ethical_Guardian\":") != std::string::npos);

    std::cout << "[TEST 2] Verifying valid JSON output on special characters...\n";
    int jsonCheck = std::system("./auren_ncc_engine --json \"Quote \\\"test\\\" and \\\\ slash\" | python3 -m json.tool >/dev/null");
    assert(jsonCheck == 0);

    std::cout << "[SUCCESS] All C++11 NCC engine unit tests passed!\n";
    return 0;
}
