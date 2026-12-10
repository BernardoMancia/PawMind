package com.manciastudios.pawmind;

import org.junit.Test;
import java.io.DataInputStream;
import java.io.File;
import java.io.FileInputStream;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertTrue;

public class PetArtPerformanceTest {

    private static int[] readPngMeta(File file) throws Exception {
        try (DataInputStream in = new DataInputStream(new FileInputStream(file))) {
            byte[] sig = new byte[8];
            in.readFully(sig);
            assertEquals((byte) 0x89, sig[0]);
            assertEquals((byte) 'P', sig[1]);
            assertEquals((byte) 'N', sig[2]);
            assertEquals((byte) 'G', sig[3]);
            in.readInt();
            in.readInt();
            int w = in.readInt();
            int h = in.readInt();
            in.readUnsignedByte();
            int colorType = in.readUnsignedByte();
            return new int[]{w, h, colorType};
        }
    }

    @Test
    public void calculateInSampleSizeReducesLargeAtlasSafely() {
        assertEquals(4, PetArt.calculateInSampleSize(3072, 2048, 768, 512));
        assertEquals(8, PetArt.calculateInSampleSize(2048, 2048, 256, 256));
        assertEquals(1, PetArt.calculateInSampleSize(256, 256, 256, 256));
    }

    @Test
    public void furryArtAssetsExistHaveTransparencyAndFitMemoryBudget() throws Exception {
        String[] ids = {"palacio", "lupy", "dokkie", "delphy", "luke"};
        for (String id : ids) {
            File f = new File("src/main/assets/art/" + id + "-furry.png");
            assertTrue("Missing furry art: " + id, f.isFile());
            int[] meta = readPngMeta(f);
            assertTrue(meta[0] >= 512 && meta[1] >= 512);
            assertTrue("Furry art must have alpha channel: " + id, meta[2] == 6 || meta[2] == 4);
            int sample = PetArt.calculateInSampleSize(meta[0], meta[1], PetArt.DEFAULT_TARGET_SIZE, PetArt.DEFAULT_TARGET_SIZE);
            assertTrue(sample >= 2);
        }
        int fivePetCacheBytes = 5 * PetArt.DEFAULT_TARGET_SIZE * PetArt.DEFAULT_TARGET_SIZE * 4;
        assertTrue("Expected 5 furry sprites < 3 MB, got " + fivePetCacheBytes, fivePetCacheBytes < 3 * 1024 * 1024);
    }

    @Test
    public void accessoryLayersKeepOrganicFurryBaseOrVectorFallback() {
        assertEquals("palacio", PetView.resolveArtId("palacio", false, false, false, false, false, false));
        assertEquals("lupy", PetView.resolveArtId("lupy", false, false, false, false, false, false));
        assertEquals("dokkie", PetView.resolveArtId("dokkie", false, false, false, false, false, false));
        assertEquals("delphy", PetView.resolveArtId("delphy", false, false, false, false, false, false));
        assertEquals("luke", PetView.resolveArtId("luke", false, false, false, false, false, false));
        assertEquals("", PetView.resolveArtId("custom-pet", false, false, false, false, false, false));
    }
}
