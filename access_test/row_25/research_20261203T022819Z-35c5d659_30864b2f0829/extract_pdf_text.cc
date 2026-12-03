// Use installed Poppler to extract text from a documentation PDF passed by file descriptor.
#include <cstdio>
#include <memory>
#include <GlobalParams.h>
#include <PDFDoc.h>
#include <TextOutputDev.h>
#include <goo/GooString.h>

// Stream extracted text to the calling process without saving a second file.
void write_text(void* destination, const char* text, int length) {
    std::fwrite(text, 1, length, static_cast<FILE*>(destination));
}

// Open the supplied in-memory PDF and extract its pages in document order.
int main(int argument_count, char** argument_values) {
    if (argument_count != 2) {
        return 2;
    }
    globalParams = std::make_unique<GlobalParams>();
    PDFDoc document(std::make_unique<GooString>(argument_values[1]));
    if (!document.isOk()) {
        return 3;
    }
    TextOutputDev text_device(write_text, stdout, false, 0, false);
    if (!text_device.isOk()) {
        return 4;
    }
    document.displayPages(&text_device, 1, document.getNumPages(), 72, 72, 0, false, false, false);
    return 0;
}
