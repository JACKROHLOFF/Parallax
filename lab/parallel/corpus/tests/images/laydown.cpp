// laydown IMAGE: every file of a disk image as Darling's own reader (darling-dmg) gives it: "kind mode size hash path", a line each. For comparing with another reader.
#include "DiskImage.h"
#include "unichar.h"
#include <openssl/sha.h>
#include <cstdio>
#include <functional>
#include <sys/stat.h>
int main(int argc, char** argv)
{
	int lost = 0;
	try {
		DiskImage image;
		openDiskImage(argv[1], image);
		if (!image.volume) { puts("! no volume"); return 1; }
		printf("# %s\n", image.volume->filesystemKind());
		std::vector<char> buffer(1 << 20);
		std::function<void(const std::string&)> walk = [&](const std::string& folder) {
			std::map<std::string, struct stat> entries;
			try { entries = image.volume->listDirectory(folder); } catch (const std::exception& e) { printf("! folder %s: %s\n", folder.c_str(), e.what()); lost++; return; }
			for (auto& e : entries) {
				if (e.first == "." || e.first == "..") continue;
				std::string path = folder == "/" ? "/" + e.first : folder + "/" + e.first;
				try {
					if (S_ISDIR(e.second.st_mode)) { printf("d %o 0 - %s\n", e.second.st_mode & 07777, path.c_str()); walk(path); continue; }
					auto file = image.volume->openFile(path); SHA256_CTX c; SHA256_Init(&c); uint64_t at = 0; unsigned char h[32]; char hex[33];
					for (int32_t n; (n = file->read(buffer.data(), buffer.size(), at)) > 0; at += n) SHA256_Update(&c, buffer.data(), n);
					SHA256_Final(h, &c); for (int i = 0; i < 16; i++) snprintf(hex + 2 * i, 3, "%02x", h[i]);
					printf("%c %o %llu %s %s\n", S_ISLNK(e.second.st_mode) ? 'l' : 'f', e.second.st_mode & 07777, (unsigned long long) at, hex, path.c_str());
				} catch (const std::exception& x) { printf("! %s: %s\n", path.c_str(), x.what()); lost++; }
			}
		};
		walk("/");
	} catch (const std::exception& e) { printf("! image: %s\n", e.what()); return 1; }
	return lost != 0;
}
