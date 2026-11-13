unsigned char Find_File(unsigned char df, unsigned int fid) {
    unsigned char i;
    for (i = 0; i < NUM_AU_FILES; i++) {
        if (au_files[i].df == df && au_files[i].fid == fid) return i;
    }
    return 0xFF;
}
