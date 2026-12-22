# OnCloud · Render

Writes the EXR frames of each Run into the task's pack and registers the version. OnCloud fills the folder, the file
name and the frame numbers for you.

1. Connect the images. For a matte, connect the mask too; connect frames to keep the plate's frame numbers.
2. Choose what to write: **Contents** (Colour, Colour + alpha, Depth or Alpha only), **Precision** (Half or Float;
   Depth is always Float) and **Colour space** (ACEScg unless the task asks for another).
3. Choose **Each Run**: a new pack every time, or overwrite the newest pack. The line at the bottom of the node shows
   where the next Run lands: the pack, whether it is new or overwrites, and the version.
4. Press **Run**. OnCloud writes the EXRs into the task's pack and registers the version.

Under **More** you can give the version a description or pick another version.
