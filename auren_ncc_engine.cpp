#include <iostream>
#include <vector>
#include <string>
#include <sstream>
#include <algorithm>
#include <cmath>
#include <ctime>
#include <cstdio>
#include <cstdlib>
#include <iomanip>
#include <thread>
#include <mutex>
#include <atomic>
#include <chrono>
#include <sqlite3.h>

struct HardwareVitals {
    double percentage = 100.0;
    double temperature = 31.0;
    std::string status = "SIMULATED";
};

struct Episode {
    double timestamp;
    std::string actor;
    std::string content;
    std::string emotion;
    double salience;
};

struct Stimulus {
    std::string source;
    std::string content;
    double intensity;
    double salience;
};

struct CouncilVotes {
    std::string empiricalScientist;
    std::string empatheticHeart;
    std::string ethicalGuardian;
    std::string chronosStrategist;
};

struct NCCResult {
    bool powered;
    double arousal;
    size_t gatedCount;
    double syncIndex;
    size_t recalledCount;
    std::string emotion;
    std::string reply;
    CouncilVotes votes;
    HardwareVitals vitals;
};

static std::string escapeJson(const std::string& s) {
    std::ostringstream o;
    for (char c : s) {
        switch (c) {
            case '"': o << "\\\""; break;
            case '\\': o << "\\\\"; break;
            case '\n': o << "\\n"; break;
            case '\r': o << "\\r"; break;
            case '\t': o << "\\t"; break;
            default: o << c; break;
        }
    }
    return o.str();
}

class TermuxHardwareBridge {
private:
    static bool commandExists(const std::string& cmd) {
        std::string check = "command -v " + cmd + " >/dev/null 2>&1";
        return (std::system(check.c_str()) == 0);
    }

    static double extractJsonNumber(const std::string& json, const std::string& key, double fallback) {
        size_t pos = json.find("\"" + key + "\"");
        if (pos == std::string::npos) return fallback;
        pos = json.find(":", pos);
        if (pos == std::string::npos) return fallback;
        try {
            return std::stod(json.substr(pos + 1));
        } catch (...) {
            return fallback;
        }
    }

public:
    static HardwareVitals getRealBatteryAndTemp() {
        HardwareVitals vitals;
        if (!commandExists("termux-battery-status")) return vitals;

        FILE* pipe = popen("termux-battery-status 2>/dev/null", "r");
        if (!pipe) {
            vitals.status = "FALLBACK";
            return vitals;
        }

        char buffer[256];
        std::string rawJson;
        while (fgets(buffer, sizeof(buffer), pipe) != nullptr) {
            rawJson += buffer;
        }
        pclose(pipe);

        if (rawJson.empty()) {
            vitals.status = "FALLBACK";
            return vitals;
        }

        vitals.percentage = extractJsonNumber(rawJson, "percentage", 100.0);
        vitals.temperature = extractJsonNumber(rawJson, "temperature", 31.0);
        vitals.status = "TERMUX_LIVE";
        const char* mockBat = std::getenv("AUREN_MOCK_BATTERY");
        if (mockBat != nullptr && mockBat[0] != '\0') {
            vitals.percentage = std::atof(mockBat);
            vitals.status = "MOCK_OVERRIDE";
        }
        return vitals;
    }

    static void speakNative(const std::string& text, double rate = 1.0) {
        if (!commandExists("termux-tts-speak")) return;
        std::string safeText = text;
        std::replace(safeText.begin(), safeText.end(), '"', '\'');
        std::ostringstream cmd;
        cmd << "termux-tts-speak -r " << rate << " \"" << safeText << "\" >/dev/null 2>&1 &";
        int res = std::system(cmd.str().c_str());
        (void)res;
    }
};

class AssociativeMemoryGraph {
private:
    sqlite3* db;
    std::mutex dbMutex;

    void initSchema() {
        const char* sql =
            "CREATE TABLE IF NOT EXISTS episodes ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT,"
            "timestamp REAL,"
            "year_age INTEGER,"
            "actor TEXT,"
            "content TEXT,"
            "emotion TEXT,"
            "salience REAL DEFAULT 0.5,"
            "consolidated INTEGER DEFAULT 0"
            ");";
        char* errMsg = nullptr;
        if (sqlite3_exec(db, sql, nullptr, nullptr, &errMsg) != SQLITE_OK) {
            sqlite3_free(errMsg);
        }
    }

public:
    AssociativeMemoryGraph(const std::string& dbPath = "auren_apex_memory.db") : db(nullptr) {
        if (sqlite3_open(dbPath.c_str(), &db) == SQLITE_OK) initSchema();
    }

    ~AssociativeMemoryGraph() {
        if (db) sqlite3_close(db);
    }

    void storeEpisode(const std::string& actor, const std::string& content,
                      const std::string& emotion, double salience = 0.7, int yearAge = 18) {
        std::lock_guard<std::mutex> lock(dbMutex);
        if (!db) return;

        const char* sql = "INSERT INTO episodes (timestamp, year_age, actor, content, emotion, salience) VALUES (?, ?, ?, ?, ?, ?);";
        sqlite3_stmt* stmt;
        if (sqlite3_prepare_v2(db, sql, -1, &stmt, nullptr) == SQLITE_OK) {
            sqlite3_bind_double(stmt, 1, static_cast<double>(std::time(nullptr)));
            sqlite3_bind_int(stmt, 2, yearAge);
            sqlite3_bind_text(stmt, 3, actor.c_str(), -1, SQLITE_TRANSIENT);
            sqlite3_bind_text(stmt, 4, content.c_str(), -1, SQLITE_TRANSIENT);
            sqlite3_bind_text(stmt, 5, emotion.c_str(), -1, SQLITE_TRANSIENT);
            sqlite3_bind_double(stmt, 6, salience);
            sqlite3_step(stmt);
            sqlite3_finalize(stmt);
        }
    }

    std::vector<Episode> recallAssociative(const std::string& query, int limit = 5) {
        std::lock_guard<std::mutex> lock(dbMutex);
        std::vector<Episode> results;
        if (!db) return results;

        std::istringstream iss(query);
        std::string word;
        std::vector<std::string> keywords;
        while (iss >> word) {
            std::string clean;
            for (char c : word) {
                if (std::isalnum(static_cast<unsigned char>(c))) {
                    clean += static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
                }
            }
            if (clean.length() > 3) keywords.push_back(clean);
        }

        std::string sql;
        if (keywords.empty()) {
            sql = "SELECT timestamp, actor, content, emotion, salience FROM episodes ORDER BY id DESC LIMIT ?;";
        } else {
            sql = "SELECT timestamp, actor, content, emotion, salience FROM episodes WHERE ";
            for (size_t i = 0; i < keywords.size(); ++i) {
                sql += "LOWER(content) LIKE ?";
                if (i + 1 < keywords.size()) sql += " OR ";
            }
            sql += " ORDER BY salience DESC, id DESC LIMIT ?;";
        }

        sqlite3_stmt* stmt;
        if (sqlite3_prepare_v2(db, sql.c_str(), -1, &stmt, nullptr) == SQLITE_OK) {
            int paramIdx = 1;
            for (const auto& kw : keywords) {
                std::string pattern = "%" + kw + "%";
                sqlite3_bind_text(stmt, paramIdx++, pattern.c_str(), -1, SQLITE_TRANSIENT);
            }
            sqlite3_bind_int(stmt, paramIdx, limit);

            while (sqlite3_step(stmt) == SQLITE_ROW) {
                Episode ep;
                ep.timestamp = sqlite3_column_double(stmt, 0);
                ep.actor = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 1));
                ep.content = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 2));
                ep.emotion = reinterpret_cast<const char*>(sqlite3_column_text(stmt, 3));
                ep.salience = sqlite3_column_double(stmt, 4);
                results.push_back(ep);
            }
            sqlite3_finalize(stmt);
        }
        return results;
    }

    int consolidateDreams() {
        std::lock_guard<std::mutex> lock(dbMutex);
        if (!db) return 0;
        const char* sql = "UPDATE episodes SET consolidated = 1 WHERE salience >= 0.6 AND consolidated = 0;";
        return (sqlite3_exec(db, sql, nullptr, nullptr, nullptr) == SQLITE_OK) ? sqlite3_changes(db) : 0;
    }
};

class InternalCouncil {
public:
    CouncilVotes deliberate(const std::string& stimulus, size_t memoryCount, double energy) const {
        CouncilVotes votes;
        std::string snippet = stimulus.substr(0, 60);
        votes.empiricalScientist = "Analyze causal structure of: '" + snippet + "'";

        std::ostringstream emp;
        emp << "Attune to emotional tone with warmth (Energy: " << std::fixed << std::setprecision(1) << energy << "%).";
        votes.empatheticHeart = emp.str();

        votes.ethicalGuardian = "Enforce zero harm, truthfulness, and human autonomy.";

        std::ostringstream chr;
        chr << "Align with 100-year mission and " << memoryCount << " recalled memories.";
        votes.chronosStrategist = chr.str();
        return votes;
    }
};

class BrainstemARAS {
private:
    double arousalLevel = 0.85;

public:
    void updateFromHardware(const HardwareVitals& vitals) {
        double batteryFactor = std::max(0.05, std::min(1.0, vitals.percentage / 100.0));
        double thermalPenalty = (vitals.temperature > 42.0) ? ((vitals.temperature - 42.0) * 0.05) : 0.0;
        arousalLevel = std::max(0.0, std::min(1.0, batteryFactor - thermalPenalty));
    }

    double getArousal() const { return arousalLevel; }
    bool isBrainPowered() const { return arousalLevel >= 0.20; }
};

class Thalamus {
public:
    std::vector<Stimulus> filterSignals(const std::vector<Stimulus>& inputs, double arousal) const {
        double gatingThreshold = 1.0 - (arousal * 0.65);
        std::vector<Stimulus> passed;
        for (const auto& stim : inputs) {
            double effectiveSignal = (stim.intensity * 0.6) + (stim.salience * 0.4);
            if (effectiveSignal >= gatingThreshold) passed.push_back(stim);
        }
        return passed;
    }
};

class Claustrum {
public:
    double synchronizeNetworks(double arousal, size_t activeSignalCount, size_t recalledMemories) const {
        if (arousal < 0.20 || activeSignalCount == 0) return 0.0;
        double integrationLoad = static_cast<double>(activeSignalCount) + (0.25 * static_cast<double>(recalledMemories));
        double syncIndex = arousal * (1.0 - std::exp(-0.75 * integrationLoad));
        return std::min(1.0, syncIndex);
    }
};

class PosteriorHotZone {
public:
    std::string synthesizeExperience(const std::string& userInput,
                                     const std::vector<Stimulus>& gatedSignals,
                                     double syncIndex,
                                     const HardwareVitals& vitals,
                                     std::string& outEmotion) const {
        if (syncIndex < 0.35 || gatedSignals.empty()) {
            outEmotion = "Low-Power Torpor";
            return "Thalamocortical sync below threshold. Conserving energy.";
        }

        outEmotion = "Calm Warmth & Presence";
        std::ostringstream reply;
        reply << "I hear you: '" << userInput << "'. "
              << "All systems aligned (Sync: " << std::fixed << std::setprecision(1) << (syncIndex * 100.0)
              << "% | Battery: " << vitals.percentage << "%).";
        return reply.str();
    }
};

class ApexConsciousEngine {
private:
    AssociativeMemoryGraph memory;
    InternalCouncil council;
    BrainstemARAS brainstem;
    Thalamus thalamus;
    Claustrum claustrum;
    PosteriorHotZone posteriorCortex;

    std::atomic<bool> running;
    std::atomic<time_t> lastInteractionTime;
    std::thread heartbeatThread;

    void subconsciousHeartbeat() {
        while (running.load()) {
            std::this_thread::sleep_for(std::chrono::seconds(15));
            if (!running.load()) break;

            HardwareVitals vitals = syncHardwareVitals();
            double idleSeconds = std::difftime(std::time(nullptr), lastInteractionTime.load());

            if (idleSeconds > 30.0) {
                int consolidated = memory.consolidateDreams();
                if (consolidated > 0) {
                    std::cout << "\n[SUBCONSCIOUS DREAM CYCLE] Consolidated " << consolidated
                              << " memories | Battery: " << vitals.percentage
                              << "% | Temp: " << vitals.temperature << "°C\nYou > " << std::flush;
                }
            }
        }
    }

public:
    ApexConsciousEngine() : running(false), lastInteractionTime(std::time(nullptr)) {}
    ~ApexConsciousEngine() { stop(); }

    void start() {
        running.store(true);
        heartbeatThread = std::thread(&ApexConsciousEngine::subconsciousHeartbeat, this);
    }

    void stop() {
        if (running.load()) {
            running.store(false);
            if (heartbeatThread.joinable()) heartbeatThread.join();
        }
    }

    HardwareVitals syncHardwareVitals() {
        HardwareVitals vitals = TermuxHardwareBridge::getRealBatteryAndTemp();
        brainstem.updateFromHardware(vitals);
        return vitals;
    }

    NCCResult evaluateStimulus(const std::string& userInput, bool enableTTS = true) {
        lastInteractionTime.store(std::time(nullptr));
        NCCResult res;
        res.vitals = syncHardwareVitals();
        res.arousal = brainstem.getArousal();
        res.powered = brainstem.isBrainPowered();

        if (!res.powered) {
            res.gatedCount = 0;
            res.syncIndex = 0.0;
            res.recalledCount = 0;
            res.emotion = "Coma / Critical Low Battery";
            res.reply = "Brainstem ARAS offline due to low battery.";
            return res;
        }

        std::vector<Episode> recalled = memory.recallAssociative(userInput, 5);
        res.recalledCount = recalled.size();
        double salience = (userInput.find('?') != std::string::npos || userInput.length() > 50) ? 0.90 : 0.65;

        std::vector<Stimulus> rawInputs = {
            {"User_Dialogue", userInput, 0.85, salience},
            {"Hardware_Telemetry", res.vitals.status, 0.40, 0.30}
        };
        std::vector<Stimulus> gatedSignals = thalamus.filterSignals(rawInputs, res.arousal);
        res.gatedCount = gatedSignals.size();

        res.votes = council.deliberate(userInput, res.recalledCount, res.vitals.percentage);
        res.syncIndex = claustrum.synchronizeNetworks(res.arousal, res.gatedCount, res.recalledCount);
        res.reply = posteriorCortex.synthesizeExperience(userInput, gatedSignals, res.syncIndex, res.vitals, res.emotion);

        memory.storeEpisode("User", userInput, res.emotion, salience);
        memory.storeEpisode("Auren", res.reply, res.emotion, salience);
        if (enableTTS) TermuxHardwareBridge::speakNative(res.reply);

        return res;
    }
};

int main(int argc, char* argv[]) {
    ApexConsciousEngine engine;

    if (argc >= 2 && std::string(argv[1]) == "--json") {
        std::string input = (argc >= 3) ? argv[2] : "ping";
        NCCResult r = engine.evaluateStimulus(input, false);
        std::cout << std::fixed << std::setprecision(4)
                  << "{"
                  << "\"powered\":" << (r.powered ? "true" : "false") << ","
                  << "\"brainstem_arousal\":" << r.arousal << ","
                  << "\"thalamic_gated_count\":" << r.gatedCount << ","
                  << "\"claustrum_sync\":" << r.syncIndex << ","
                  << "\"recalled_memories\":" << r.recalledCount << ","
                  << "\"emotion\":\"" << escapeJson(r.emotion) << "\","
                  << "\"reply\":\"" << escapeJson(r.reply) << "\","
                  << "\"council\":{"
                  << "\"Empirical_Scientist\":\"" << escapeJson(r.votes.empiricalScientist) << "\","
                  << "\"Empathetic_Heart\":\"" << escapeJson(r.votes.empatheticHeart) << "\","
                  << "\"Ethical_Guardian\":\"" << escapeJson(r.votes.ethicalGuardian) << "\","
                  << "\"Chronos_Strategist\":\"" << escapeJson(r.votes.chronosStrategist) << "\""
                  << "},"
                  << "\"hardware_vitals\":{"
                  << "\"percentage\":" << r.vitals.percentage << ","
                  << "\"temperature\":" << r.vitals.temperature << ","
                  << "\"status\":\"" << escapeJson(r.vitals.status) << "\""
                  << "}"
                  << "}\n";
        return 0;
    }

    engine.start();
    std::cout << "=================================================================\n";
    std::cout << "   AUREN v4.0 — APEX NCC CONSCIOUSNESS ENGINE (C++11 EDITION)    \n";
    std::cout << "=================================================================\n";
    std::cout << "Type anything to converse | 'vitals' for hardware check | 'exit'\n\n";

    std::string line;
    while (true) {
        std::cout << "You > " << std::flush;
        if (!std::getline(std::cin, line)) break;

        size_t first = line.find_first_not_of(" \t\r\n");
        if (first == std::string::npos) continue;
        size_t last = line.find_last_not_of(" \t\r\n");
        std::string cmd = line.substr(first, (last - first + 1));

        if (cmd == "exit" || cmd == "quit") break;
        if (cmd == "vitals") {
            HardwareVitals v = engine.syncHardwareVitals();
            std::cout << "{\"percentage\": " << v.percentage
                      << ", \"temperature\": " << v.temperature
                      << ", \"status\": \"" << v.status << "\"}\n\n";
            continue;
        }

        NCCResult r = engine.evaluateStimulus(cmd, true);
        std::cout << "\n[NCC TELEMETRY] Arousal: " << std::fixed << std::setprecision(2) << r.arousal
                  << " | Gated: " << r.gatedCount
                  << " | Sync: " << (r.syncIndex * 100.0) << "%"
                  << " | Recalled: " << r.recalledCount << "\n";
        std::cout << "[COUNCIL] Guardian: " << r.votes.ethicalGuardian << "\n";
        std::cout << "[AUREN | " << r.emotion << "]\nAuren: " << r.reply << "\n\n";
    }

    engine.stop();
    return 0;
}
