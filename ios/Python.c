#include <Python/Python.h>

int sg_run_python(const char *home, const char *script) {
    PyConfig config;
    PyConfig_InitIsolatedConfig(&config);
    config.write_bytecode = 0;
    PyStatus status = PyConfig_SetBytesString(&config, &config.home, home);
    if (!PyStatus_Exception(status)) status = Py_InitializeFromConfig(&config);
    PyConfig_Clear(&config);
    if (PyStatus_Exception(status)) return 1;
    FILE *file = fopen(script, "r");
    return file ? PyRun_SimpleFileEx(file, script, 1) : 2;
}
