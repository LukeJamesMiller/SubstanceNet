// Extract text from a saved IRS guide using the system Poppler library.
#include <memory>
#include <GlobalParams.h>
#include <PDFDoc.h>
#include <TextOutputDev.h>
#include <goo/GooString.h>

int main(int argument_count, char **arguments) {
    if (argument_count != 2) return 1;
    globalParams = std::make_unique<GlobalParams>();
    globalParams->setTextEncoding("UTF-8");
    PDFDoc document(std::make_unique<GooString>(arguments[1]));
    if (!document.isOk()) return 2;
    TextOutputDev output("-", true, 0, false, false);
    if (!output.isOk()) return 3;
    document.displayPages(&output, 1, document.getNumPages(), 72, 72, 0, true, false, false);
    return 0;
}
