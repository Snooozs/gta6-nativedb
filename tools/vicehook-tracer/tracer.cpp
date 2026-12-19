// MIT License — gta6-nativedb contributors
// Minimal targeted native verifier template for ViceHook (.asi).
// Only executes explicitly queued hashes on F11; never loops blindly.

#include <windows.h>
#include <cstdint>
#include <cstdio>
#include <fstream>
#include <sstream>
#include <string>
#include <vector>

#include "main.h"

namespace {

struct QueueItem {
    uint64_t hash = 0;
    std::vector<uint64_t> args;
    std::string raw;
};

std::vector<QueueItem> load_queue(const char* path) {
    std::vector<QueueItem> items;
    std::ifstream in(path);
    std::string line;
    while (std::getline(in, line)) {
        if (line.empty() || line[0] == '#') continue;
        std::istringstream iss(line);
        std::string hash_str;
        if (!(iss >> hash_str)) continue;

        QueueItem item;
        item.hash = std::strtoull(hash_str.c_str(), nullptr, 16);
        item.raw = line;

        std::string tok;
        while (iss >> tok) {
            item.args.push_back(std::strtoull(tok.c_str(), nullptr, 0));
        }
        if (item.hash != 0) items.push_back(item);
    }
    return items;
}

void log_result(const char* path, const QueueItem& item, uint64_t* ret) {
    std::ofstream out(path, std::ios::app);
    char hex_hash[32];
    std::snprintf(hex_hash, sizeof(hex_hash), "0x%016llX", static_cast<unsigned long long>(item.hash));
    out << "{\"hash\":\"" << hex_hash << "\",\"args_count\":" << item.args.size()
        << ",\"ret0\":\"0x" << std::hex << std::uppercase << (ret ? ret[0] : 0) << std::dec
        << "\",\"verified_in_game\":false,\"note\":\"review behavior manually\"}\n";
}

void script_main() {
    auto queue = load_queue("mods\\verifier_queue.txt");
    size_t cursor = 0;
    bool was_down = false;

    while (true) {
        const bool down = (GetAsyncKeyState(VK_F11) & 0x8000) != 0;
        if (down && !was_down && cursor < queue.size()) {
            const auto& item = queue[cursor++];
            nativeInit(item.hash);
            for (uint64_t a : item.args) nativePush64(a);
            uint64_t* ret = nativeCall();
            log_result("mods\\nativedb-results.jsonl", item, ret);
        }
        was_down = down;
        scriptWait(0);
    }
}

} // namespace

BOOL APIENTRY DllMain(HMODULE module, DWORD reason, LPVOID) {
    if (reason == DLL_PROCESS_ATTACH) {
        scriptRegister(module, script_main);
    } else if (reason == DLL_PROCESS_DETACH) {
        scriptUnregister(module);
    }
    return TRUE;
}
