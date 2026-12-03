// Extract readable ARCOS report text for local checks using Poppler 24.02.0.
#include <GlobalParams.h>
#include <PDFDoc.h>
#include <TextOutputDev.h>
#include <goo/GooString.h>

int main(int argument_count, char **arguments) {
    if (argument_count != 2) return 2;
    globalParams = std::make_unique<GlobalParams>();
    globalParams->setTextEncoding("UTF-8");
    auto filename = std::make_unique<GooString>(arguments[1]);
    PDFDoc document(std::move(filename));
    if (!document.isOk()) return 3;
    TextOutputDev output("-", true, 0, false, false);
    if (!output.isOk()) return 4;
    document.displayPages(&output, 1, document.getNumPages(), 72, 72, 0, false, true, false);
    return 0;
}
