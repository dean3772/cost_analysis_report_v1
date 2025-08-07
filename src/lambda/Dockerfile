# AWS Cost Analytics Lambda Container
FROM public.ecr.aws/lambda/python:3.9

# Container metadata
LABEL description="AWS Cost Analytics Lambda Function"

# Install system dependencies for matplotlib and other packages
RUN yum update -y && \
    yum install -y \
    gcc \
    gcc-c++ \
    freetype-devel \
    libpng-devel \
    && yum clean all

# Copy requirements and install Python dependencies
COPY requirements.txt ${LAMBDA_TASK_ROOT}
RUN pip install --no-cache-dir -r requirements.txt

# Copy function code
COPY main.py ${LAMBDA_TASK_ROOT}

# Set the CMD to your handler
CMD ["main.lambda_handler"]
