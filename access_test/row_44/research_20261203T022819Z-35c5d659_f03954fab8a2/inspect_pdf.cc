// Inspect PDF text locally without modifying the source files.
// Built against Poppler 24.02.0 (pkg-config poppler).
#include <iostream>
#include <memory>
#include <GlobalParams.h>
#include <PDFDoc.h>
#include <TextOutputDev.h>
#include <goo/GooString.h>

// Print extracted text to the requested output, failing on unreadable PDFs.
int main(int argument_count, char **arguments) {
    constexpr double points_per_inch = 72.0;
    if (argument_count != 3) return 2;
    globalParams = std::make_unique<GlobalParams>();
    PDFDoc document(std::make_unique<GooString>(arguments[1]));
    if (!document.isOk()) return 3;
    TextOutputDev output(arguments[2], true, 0.0, false, false);
    if (!output.isOk()) return 4;
    document.displayPages(&output, 1, document.getNumPages(), points_per_inch,
                          points_per_inch, 0, false, true, false);
    std::cerr << "Decoded " << document.getNumPages() << " pages.\n";
}
