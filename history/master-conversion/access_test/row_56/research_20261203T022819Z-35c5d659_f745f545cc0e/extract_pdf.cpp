// Extract text for offline inspection of the saved LEHD technical PDFs.
#include <memory>
#include <GlobalParams.h>
#include <PDFDoc.h>
#include <TextOutputDev.h>
#include <goo/GooString.h>

int main(int argument_count, char **arguments) {
    if (argument_count != 3) return 1;
    globalParams = std::make_unique<GlobalParams>();
    PDFDoc document(std::make_unique<GooString>(arguments[1]));
    if (!document.isOk()) return 2;
    TextOutputDev text_output(arguments[2], true, 0.0, false, false);
    if (!text_output.isOk()) return 3;
    constexpr double dots_per_inch = 72.0;
    document.displayPages(&text_output, 1, document.getNumPages(), dots_per_inch,
                          dots_per_inch, 0, true, false, false);
}
