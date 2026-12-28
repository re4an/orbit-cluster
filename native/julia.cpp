// Optional CPU kernel. The Python reference uses the same recurrence.
#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API __attribute__((visibility("default")))
#endif
extern "C" API void orbit_render(double a, double b, int width, int height,
                                 unsigned char *pixels) {
    for (int i = 0; i < height; ++i) {
        for (int j = 0; j < width; ++j) {
            double x = double(2*j-width)/height, y = double(2*i-height)/height;
            int k = 0;
            while (k < 95 && x*x + y*y < 4) {
                const double real = x*x - y*y + a;
                y = 2*x*y + b;
                x = real;
                ++k;
            }
            pixels[i*width+j] = k < 95 ? k : 0;
        }
    }
}
