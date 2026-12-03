// Extract locally saved PDF documentation using the system Poppler library.
#include <memory>
#include <GlobalParams.h>
#include <PDFDoc.h>
#include <TextOutputDev.h>
#include <goo/GooString.h>

constexpr double EXTRACT_RESOLUTION = 72.0;

int main(int argument_count, char **arguments) {
    if (argument_count != 3) {
        return 1;
    }
    globalParams = std::make_unique<GlobalParams>();
    PDFDoc document(std::make_unique<GooString>(arguments[1]));
    if (!document.isOk()) {
        return 2;
    }
    TextOutputDev output(arguments[2], false, 0.0, false, false);
    if (!output.isOk()) {
        return 3;
    }
    document.displayPages(&output, 1, document.getNumPages(), EXTRACT_RESOLUTION,
                          EXTRACT_RESOLUTION, 0, false, false, false);
}
