// Extract text for local review without changing the two downloaded PDFs.
#include <GlobalParams.h>
#include <PDFDoc.h>
#include <TextOutputDev.h>
#include <goo/GooString.h>

int main(int argument_count, char **arguments) {
    if (argument_count != 3) return 2;
    globalParams = std::make_unique<GlobalParams>();
    globalParams->setTextEncoding("UTF-8");
    PDFDoc document(std::make_unique<GooString>(arguments[1]));
    if (!document.isOk()) return 3;
    TextOutputDev output(arguments[2], true, 0, false, false);
    if (!output.isOk()) return 4;
    document.displayPages(&output, 1, document.getNumPages(), 72, 72, 0, false, true, false);
    return 0;
}
