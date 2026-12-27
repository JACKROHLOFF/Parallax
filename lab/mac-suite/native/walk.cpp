// walk IMAGE...: reads each disk image as the file system does, everything in it, whole and in pieces at random places. To be built with the address sanitizer. A test.
#include "DiskImage.h"
#include "ReadOnlyVolume.h"
#include "Reader.h"
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <random>
#include <sys/stat.h>
#include <vector>
#include <memory>
static size_t files, folders, bytes; static std::mt19937 dice(1);
static void walk(ReadOnlyVolume& v, const std::string& path) {
	folders++;
	for (auto& e : v.listDirectory(path.empty() ? "/" : path)) {
		std::string at = path + "/" + e.first; if (e.first == "." || e.first == "..") continue;
		struct stat st = v.stat(at); for (auto& name : v.listXattr(at)) v.getXattr(at, name);
		if (S_ISDIR(st.st_mode)) { walk(v, at); continue; }
		files++; auto f = v.openFile(at); std::vector<uint8_t> whole(st.st_size), part(131072);
		for (uint64_t o = 0; o < whole.size(); o += part.size()) { int n = std::min<uint64_t>(part.size(), whole.size() - o); if (f->read(&whole[o], n, o) != n) printf("SHORT %s at %zu\n", at.c_str(), size_t(o)); bytes += n; }
		for (int i = 0; i < 6 && !whole.empty(); i++) { uint64_t o = dice() % whole.size(); int n = std::min<uint64_t>(1 + dice() % part.size(), whole.size() - o); if (f->read(part.data(), n, o) != n || memcmp(part.data(), &whole[o], n)) printf("WRONG %s at %zu\n", at.c_str(), size_t(o)); }
	}
}
int main(int c, char** v) { for (int i = 1; i < c; i++) try { DiskImage image; openDiskImage(v[i], image); auto volume = image.openVolume(); walk(*volume, ""); printf("%s: %s: %zu files, %zu folders, %zu MB\n", v[i], volume->volumeName().c_str(), files, folders, bytes >> 20); files = folders = bytes = 0; } catch (const std::exception& e) { printf("%s: %s\n", v[i], e.what()); } }
