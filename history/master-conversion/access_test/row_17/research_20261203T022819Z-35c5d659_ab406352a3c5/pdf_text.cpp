// Extract documentation text from a saved PDF without modifying its bytes.
#include <GlobalParams.h>
#include <PDFDoc.h>
#include <TextOutputDev.h>
#include <goo/GooString.h>
#include <memory>

namespace {
constexpr int FIRST_PAGE = 1;
constexpr double DPI = 72.0;
}

int main(int argument_count, char **arguments) {
    if (argument_count != 2) return 1;
    globalParams = std::make_unique<GlobalParams>();
    PDFDoc document(std::make_unique<GooString>(arguments[1]));
    if (!document.isOk()) return 2;
    TextOutputDev text_output("-", false, 0, false, false);
    if (!text_output.isOk()) return 3;
    document.displayPages(&text_output, FIRST_PAGE, document.getNumPages(), DPI, DPI,
                          0, false, false, false);
    return 0;
}
