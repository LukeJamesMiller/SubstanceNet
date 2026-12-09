// Extract the already saved publisher guide locally without fetching it again.
#include <GlobalParams.h>
#include <PDFDoc.h>
#include <TextOutputDev.h>
#include <goo/GooString.h>
#include <memory>

int main(int argument_count, char **arguments) {
    if (argument_count != 3) return 2;
    globalParams = std::make_unique<GlobalParams>();
    PDFDoc document(std::make_unique<GooString>(arguments[1]));
    if (!document.isOk()) return 3;
    TextOutputDev text_output(arguments[2], true, 0, false, false);
    if (!text_output.isOk()) return 4;
    document.displayPages(&text_output, 1, document.getNumPages(), 72, 72, 0, true, false, false);
}
