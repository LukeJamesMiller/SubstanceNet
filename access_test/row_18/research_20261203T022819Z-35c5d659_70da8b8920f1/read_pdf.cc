// Extract the published PDF's text locally, without network access.
#include <GlobalParams.h>
#include <PDFDoc.h>
#include <TextOutputDev.h>
#include <goo/GooString.h>
#include <memory>

// Emit layout-preserving text to standard output for offline review and screening.
int main(int argument_count, char **arguments) {
    if (argument_count != 2) {
        return 2;
    }
    globalParams = std::make_unique<GlobalParams>();
    PDFDoc document(std::make_unique<GooString>(arguments[1]));
    TextOutputDev output("-", true, 0.0, false, false);
    if (!document.isOk() || !output.isOk()) {
        return 1;
    }
    document.displayPages(&output, 1, document.getNumPages(), 72, 72, 0, true, false, false);
    return 0;
}
