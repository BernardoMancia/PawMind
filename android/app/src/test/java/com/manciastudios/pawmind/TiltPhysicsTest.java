package com.manciastudios.pawmind;

import org.junit.Test;
import static org.junit.Assert.*;

public final class TiltPhysicsTest {
    @Test
    public void rotationNoiseDampingBoundsAndReversal() {
        float[] portrait = TiltPhysics.screenGravity(3, 4, 0);
        float[] landscape = TiltPhysics.screenGravity(4, -3, 1);
        assertEquals(portrait[0], landscape[0], 0.001f);
        assertEquals(portrait[1], landscape[1], 0.001f);
        float[] reverse = TiltPhysics.screenGravity(-3, -4, 2);
        assertEquals(portrait[0], reverse[0], 0.001f);
        assertEquals(0f, TiltPhysics.deadZone(0.1f), 0.0f);
        assertEquals(0f, TiltPhysics.deadZone(Float.NaN), 0.0f);
        float v = 0f;
        for (int i = 0; i < 1000; i++) v = TiltPhysics.velocity(v, 100000, 0.033f, 650);
        assertTrue(v <= 650f && v > 0f);
        for (int i = 0; i < 200; i++) v = TiltPhysics.velocity(v, 0, 0.033f, 650);
        assertTrue(v < 0.1f);
        v = 200f;
        for (int i = 0; i < 50; i++) v = TiltPhysics.velocity(v, -900, 0.033f, 650);
        assertTrue(v < 0f);
        assertEquals(TiltPhysics.velocity(100, 900, 10, 650), TiltPhysics.velocity(100, 900, 0.05f, 650), 0.001f);
    }
}
