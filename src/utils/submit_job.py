from pathlib import Path
from subprocess import CalledProcessError, run

from src.utils.log.custom_logger import Logger


def submit_array_job(log_: Logger, SCRIPT_PATH: Path):
    """Submit the SLURM job."""
    try:
        result = run(
                ["sbatch", SCRIPT_PATH],
                capture_output=True,
                text=True,
                check=False
            )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip())
        log_.info(
            "Array job submitted: %s" % ( result.stdout.strip() )
        )
    except (CalledProcessError, RuntimeError) as err_:
        log_.err("Error submitting job.", err_)
    else:
        return True

    return False

def create_manifest_and_script(args, srr_list, array_size):
    """Create manifest file and SLURM submission script for array job."""
    chunk_size = (len(srr_list) + array_size - 1) // array_size
    chunks = [srr_list[i:i+chunk_size] for i in range(0, len(srr_list), chunk_size)]

    manifest_path = os.path.join(args.output_dir, "srr_manifest.txt")
    with open(manifest_path, "w") as f:
        for idx, chunk in enumerate(chunks):
            for srr in chunk:
                f.write(f"{idx}\t{srr}\n")
    logger.info(f"Manifest written: {manifest_path}")

    script_path = os.path.join(args.output_dir, "submit_array_job.sh")
    with open(script_path, "w") as f:
        f.write("#!/bin/bash\n")
        f.write(f"#SBATCH --job-name={args.job_name}\n")
        f.write(f"#SBATCH --array=0-{array_size-1}\n")
        f.write(f"#SBATCH --partition={args.partition}\n")
        f.write(f"#SBATCH --qos={PARTITION_QOS_MAP.get(args.partition, 'normal')}\n")
        # Request enough CPUs for parallel_jobs * threads
        f.write(f"#SBATCH --cpus-per-task={args.parallel_jobs * args.threads}\n")
        f.write(f"#SBATCH --mem={args.mem}\n")
        f.write(f"#SBATCH --time={args.time}\n")
        f.write(f"#SBATCH --output={args.output_dir}/slurm_%A_%a.out\n")
        f.write(f"#SBATCH --error={args.output_dir}/slurm_%A_%a.err\n")
        f.write("\n")
        # Use per-task state file
        f.write(f"STATE_FILE=\"{args.output_dir}/.state_$SLURM_ARRAY_TASK_ID.json\"\n")
        f.write(f"python {os.path.abspath(__file__)} --worker --manifest {manifest_path} ")
        f.write(f"--output-dir {args.output_dir} ")
        f.write(f"--state-file \"$STATE_FILE\" ")
    os.chmod(script_path, 0o755)
    logger.info(f"Submission script written: {script_path}")

    return script_path


def submit_array_job(script_path):
    """Submit the SLURM job."""
    try:
        result = subprocess.run(["sbatch", script_path], capture_output=True, text=True, check=False)
        if result.returncode == 0:
            logger.info(f"Array job submitted: {result.stdout.strip()}")
            return True
        else:
            logger.error(f"Submission failed: {result.stderr.strip()}")
            return False
    except Exception as e:
        logger.error(f"Error submitting: {e}")
        return False

