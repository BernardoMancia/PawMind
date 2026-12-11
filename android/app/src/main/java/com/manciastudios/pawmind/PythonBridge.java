package com.manciastudios.pawmind;

import android.content.Context;
import com.chaquo.python.PyObject;
import com.chaquo.python.Python;
import com.chaquo.python.android.AndroidPlatform;

final class PythonBridge {
    static synchronized void ensure(Context context) {
        if (!Python.isStarted()) {
            Python.start(new AndroidPlatform(context.getApplicationContext()));
        }
    }

    static synchronized PyObject module(Context context) {
        ensure(context);
        return Python.getInstance().getModule("android_brain");
    }
}
