import os
import argparse
import shlex


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Convert USD to MJCF")
    parser.add_argument("--input_path", type=str, required=True, help="Path to input LwAsset directory")
    parser.add_argument("--output_path", type=str, required=True, help="Path to output directory")
    parser.add_argument("--generate_collision", action='store_true', help="Generate collision meshes for the MJCF model")
    parser.add_argument("--smooth_normals", action='store_true', help="Smooth normals for obj files of the MJCF model")
    parser.add_argument("--skip_write_xml", action='store_true', help="Skip writing MJCF XML file")
    parser.add_argument("--preprocess_resolution", type=int, default=20, help="Preprocessing voxelization resolution for convex decomposition")
    parser.add_argument("--resolution", type=int, default=2000, help="Main voxelization resolution for convex decomposition")
    
    args = parser.parse_args()
    input_path = args.input_path
    output_path = args.output_path
    generate_collision = args.generate_collision
    smooth_normals = args.smooth_normals
    skip_write_xml = args.skip_write_xml
    preprocess_resolution = args.preprocess_resolution
    resolution = args.resolution
    
    cmd_args = ""
    if generate_collision:
        cmd_args += f" --generate_collision --preprocess_resolution={preprocess_resolution} --resolution={resolution}"
    if smooth_normals:
        cmd_args += " --smooth_normals"
    if skip_write_xml:
        cmd_args += " --skip_write_xml"
        
    if os.path.isdir(input_path):
        
        input_assets_root = os.path.join(input_path, "Assets")
        if not os.path.isdir(input_assets_root):
            raise FileNotFoundError(f"Assets directory not found in {input_path}")
        
        output_assets_root = os.path.join(output_path, "Assets")
        os.makedirs(output_assets_root, exist_ok=True)
        
        for asset_dir in os.scandir(input_assets_root):
            if asset_dir.is_dir():
                print(f"Processing asset directory: {asset_dir.path}")

                current_output_dir = os.path.join(output_assets_root, asset_dir.name)
                os.makedirs(current_output_dir, exist_ok=True)

                for file in os.scandir(asset_dir.path):
                    if file.is_file() and file.name.endswith(".usd") and ".tmp.usd" not in file.name:
                        usd_path = file.path
                        exec = "python test/usd2mjcf_test.py " + " --input_path " + shlex.quote(usd_path) + " --output_path " + shlex.quote(current_output_dir) + cmd_args
                        os.system(exec)


    else:
        output_assets_root = os.path.join(output_path, "Assets")
        os.makedirs(output_assets_root, exist_ok=True)  
        
        name_no_ext = os.path.splitext(os.path.basename(input_path))[0]      
        current_output_dir = os.path.join(output_assets_root, name_no_ext)
        os.makedirs(current_output_dir, exist_ok=True)
                
        exec = "python test/usd2mjcf_test.py " + "--input_path " + shlex.quote(input_path) + " --output_path " + shlex.quote(current_output_dir) + cmd_args
        os.system(exec)