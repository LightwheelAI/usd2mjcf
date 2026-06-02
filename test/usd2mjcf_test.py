import argparse
from lightwheel.srl.from_usd.to_mjcf import UsdToMjcf
import os

def main():
    parser = argparse.ArgumentParser(description="Convert USD to MJCF")
    parser.add_argument("--input_path", type=str, help="Path to input USD file")
    parser.add_argument("--output_path", type=str, default=None, help="Path to output MJCF file")
    parser.add_argument("--generate_collision", action='store_true', help="Generate collision meshes for the MJCF model")
    parser.add_argument("--preprocess_resolution", type=int, default=20, help="Preprocessing voxelization resolution for convex decomposition")
    parser.add_argument("--resolution", type=int, default=2000, help="Main voxelization resolution for convex decomposition")
    parser.add_argument("--smooth_normals", action='store_true', help="Smooth normals for obj files of the MJCF model")
    parser.add_argument("--skip_write_xml", action='store_true', help="Skip writing MJCF XML file")
    
    args = parser.parse_args()

    input_path = args.input_path
    output_path = args.output_path
    
    need_smooth_normals = args.smooth_normals
    
    need_generate_collision = args.generate_collision
    preprocess_resolution = args.preprocess_resolution
    resolution = args.resolution
    skip_write_xml = args.skip_write_xml
    
    
    if output_path is None:
        output_path = os.path.dirname(input_path)
        mjcf_dir = os.path.join(output_path, 'MJCF')
    else:
        mjcf_dir = output_path
    
    mjcf_file = UsdToMjcf.init_from_file(input_path).save_to_file(
        mjcf_dir, write_xml=not skip_write_xml
    )
    
    if need_smooth_normals:
        from utils.smooth_normal import smooth_normals
        smooth_normals(mjcf_dir)
        
    # Generate collision meshes from visual meshes (convex decomposition)
    if need_generate_collision:
        from utils.add_collision import add_collision_from_visual
        add_collision_from_visual(mjcf_file, preprocess_resolution=preprocess_resolution, resolution=resolution)

if __name__ == "__main__":
    main()


