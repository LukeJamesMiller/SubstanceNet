// Print text from the saved SAHIE file layout using the local Poppler library.
#include <memory>
#include <poppler/GlobalParams.h>
#include <poppler/PDFDoc.h>
#include <poppler/TextOutputDev.h>
#include <poppler/goo/GooString.h>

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
    constexpr double dots_per_inch = 72.0;
    document.displayPages(&output, 1, document.getNumPages(), dots_per_inch,
                          dots_per_inch, 0, true, false, false);
}
