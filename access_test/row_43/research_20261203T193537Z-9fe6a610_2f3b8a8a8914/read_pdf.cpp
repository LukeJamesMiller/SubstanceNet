// Extract text from a saved HUD PDF with Poppler 24.02.0.
#include <memory>
#include <GlobalParams.h>
#include <PDFDoc.h>
#include <TextOutputDev.h>
#include <goo/GooString.h>

// Write page-delimited text to standard output; leave the original PDF unchanged.
int main(int argument_count, char **arguments) {
    if (argument_count != 2) return 1;
    globalParams = std::make_unique<GlobalParams>();
    PDFDoc document(std::make_unique<GooString>(arguments[1]));
    if (!document.isOk()) return 2;
    TextOutputDev output("-", true, 0, false, false);
    if (!output.isOk()) return 3;
    document.displayPages(&output, 1, document.getNumPages(), 72, 72, 0, false, false, false);
}
