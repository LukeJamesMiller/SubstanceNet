// Extract text from one locally saved PDF for inspection. Built against Poppler 24.02.0.
#include <GlobalParams.h>
#include <PDFDoc.h>
#include <TextOutputDev.h>
#include <goo/GooString.h>
#include <memory>

int main(int argument_count, char **arguments) {
    if (argument_count != 3) return 1;
    globalParams = std::make_unique<GlobalParams>();
    PDFDoc document{std::make_unique<GooString>(arguments[1])};
    if (!document.isOk()) return 2;
    TextOutputDev output(arguments[2], false, 0, false, false);
    if (!output.isOk()) return 3;
    document.displayPages(&output, 1, document.getNumPages(), 72, 72, 0, true, false, false);
    return 0;
}
